from decimal import Decimal

from django.db.models import Q, Sum
from django.db.models.functions import Coalesce, TruncMonth

from .models import Transaction

ZERO = Decimal("0.00")


def money(value) -> Decimal:
    return Decimal(value or 0).quantize(ZERO)


def monthly_totals(year: int) -> list[dict]:
    rows = (
        Transaction.objects.filter(date__year=year)
        .annotate(month=TruncMonth("date"))
        .values("month")
        .annotate(
            income=Coalesce(Sum("amount", filter=Q(amount__gt=0)), ZERO),
            expense=Coalesce(Sum("amount", filter=Q(amount__lt=0)), ZERO),
        )
    )
    by_month = {r["month"].month: r for r in rows}
    result = []
    for m in range(1, 13):
        r = by_month.get(m)
        income = money(r["income"]) if r else ZERO
        expense = -money(r["expense"]) if r else ZERO
        result.append(
            {"month": f"{year}-{m:02d}", "income": str(income), "expense": str(expense), "net": str(income - expense)}
        )
    return result


def category_breakdown(year: int, month: int) -> list[dict]:
    rows = (
        Transaction.objects.filter(date__year=year, date__month=month, amount__lt=0)
        .values("category__id", "category__name", "category__color")
        .annotate(total=Sum("amount"))
        .order_by("total")
    )
    rows = [{**r, "total": money(r["total"])} for r in rows]
    grand = sum((-r["total"] for r in rows), ZERO)
    return [
        {
            "category_id": r["category__id"],
            "name": r["category__name"] or "Uncategorized",
            "color": r["category__color"] or "#cbd5e1",
            "total": str(-r["total"]),
            "share": round(float(-r["total"] / grand) * 100, 1) if grand else 0.0,
        }
        for r in rows
    ]
