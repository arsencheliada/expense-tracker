from collections.abc import Iterable

from .models import Category, Rule, Transaction


class Categorizer:
    """Keyword rules, longest match wins ("uber eats" beats "uber")."""

    def __init__(self, rules: Iterable[Rule]):
        self._rules = sorted(
            ((r.pattern.lower(), r.category) for r in rules), key=lambda p: len(p[0]), reverse=True
        )

    @classmethod
    def from_db(cls) -> "Categorizer":
        return cls(Rule.objects.select_related("category"))

    def match(self, description: str) -> Category | None:
        text = description.lower()
        for pattern, category in self._rules:
            if pattern in text:
                return category
        return None


def apply_rules(only_uncategorized: bool = True) -> int:
    categorizer = Categorizer.from_db()
    qs = Transaction.objects.all()
    if only_uncategorized:
        qs = qs.filter(category__isnull=True)
    changed = []
    for tx in qs.iterator():
        category = categorizer.match(tx.description)
        if category and category.id != tx.category_id:
            tx.category = category
            changed.append(tx)
    Transaction.objects.bulk_update(changed, ["category"])
    return len(changed)
