from datetime import date

from django.db import transaction as db_transaction
from django_filters import rest_framework as filters
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, parser_classes
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from . import stats
from .categorizer import apply_rules
from .csv_import import CsvFormatError, import_csv
from .merchant import merchant_key
from .models import Category, Rule, Transaction
from .serializers import CategorySerializer, RuleSerializer, TransactionSerializer

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


class TransactionFilter(filters.FilterSet):
    date_from = filters.DateFilter(field_name="date", lookup_expr="gte")
    date_to = filters.DateFilter(field_name="date", lookup_expr="lte")
    month = filters.CharFilter(method="filter_month")
    uncategorized = filters.BooleanFilter(field_name="category", lookup_expr="isnull")
    kind = filters.ChoiceFilter(choices=[("expense", "expense"), ("income", "income")], method="filter_kind")

    class Meta:
        model = Transaction
        fields = ["category"]

    def filter_month(self, qs, name, value):
        try:
            year, month = (int(p) for p in value.split("-"))
            date(year, month, 1)
        except ValueError:
            raise ValidationError({"month": "Use YYYY-MM."}) from None
        return qs.filter(date__year=year, date__month=month)

    def filter_kind(self, qs, name, value):
        return qs.filter(amount__lt=0) if value == "expense" else qs.filter(amount__gt=0)


class TransactionViewSet(viewsets.ModelViewSet):
    queryset = Transaction.objects.select_related("category")
    serializer_class = TransactionSerializer
    filterset_class = TransactionFilter
    search_fields = ["description"]
    ordering_fields = ["date", "amount"]

    @db_transaction.atomic
    def perform_update(self, serializer):
        remember = serializer.validated_data.pop("remember", False)
        tx = serializer.save()
        if remember and tx.category_id:
            pattern = self.request.data.get("rule_pattern") or merchant_key(tx.description)
            pattern = pattern.strip().lower()
            Rule.objects.update_or_create(pattern=pattern, defaults={"category_id": tx.category_id})
            apply_rules(only_uncategorized=True)

    def perform_create(self, serializer):
        serializer.validated_data.pop("remember", None)
        serializer.save()


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    pagination_class = None


class RuleViewSet(viewsets.ModelViewSet):
    queryset = Rule.objects.select_related("category")
    serializer_class = RuleSerializer
    pagination_class = None


@api_view(["POST"])
@parser_classes([MultiPartParser])
def import_view(request):
    upload = request.FILES.get("file")
    if upload is None:
        return Response({"detail": "Attach a CSV as 'file'."}, status=status.HTTP_400_BAD_REQUEST)
    if upload.size > MAX_UPLOAD_BYTES:
        return Response({"detail": "File is larger than 5 MB."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        result = import_csv(upload.read())
    except CsvFormatError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(
        {"created": result.created, "duplicates": result.duplicates, "errors": result.errors[:50]},
        status=status.HTTP_201_CREATED if result.created else status.HTTP_200_OK,
    )


@api_view(["POST"])
def recategorize_view(request):
    changed = apply_rules(only_uncategorized=request.data.get("all") is not True)
    return Response({"changed": changed})


def _int_param(request, name, default, lo, hi):
    try:
        value = int(request.query_params.get(name, default))
    except ValueError:
        raise ValidationError({name: "Must be a number."}) from None
    if not lo <= value <= hi:
        raise ValidationError({name: f"Must be between {lo} and {hi}."})
    return value


@api_view(["GET"])
def monthly_view(request):
    year = _int_param(request, "year", date.today().year, 2000, 2100)
    return Response(stats.monthly_totals(year))


@api_view(["GET"])
def categories_stats_view(request):
    today = date.today()
    year = _int_param(request, "year", today.year, 2000, 2100)
    month = _int_param(request, "month", today.month, 1, 12)
    return Response(stats.category_breakdown(year, month))


@api_view(["GET"])
def years_view(request):
    years = Transaction.objects.dates("date", "year", order="DESC")
    return Response([d.year for d in years])
