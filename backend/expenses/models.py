from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)
    color = models.CharField(max_length=7, default="#94a3b8")

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Rule(models.Model):
    """If a transaction description contains `pattern` (case-insensitive), it goes to `category`."""

    pattern = models.CharField(max_length=100, unique=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="rules")

    class Meta:
        ordering = ["pattern"]

    def __str__(self) -> str:
        return f"{self.pattern} -> {self.category}"


class Transaction(models.Model):
    date = models.DateField(db_index=True)
    description = models.CharField(max_length=255)
    # Negative = expense, positive = income. Decimal, never float, for money.
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.ForeignKey(
        Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="transactions"
    )
    # Hash of the CSV row (+ its occurrence number) so importing the same statement twice adds nothing.
    import_key = models.CharField(max_length=64, unique=True, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self) -> str:
        return f"{self.date} {self.description} {self.amount}"
