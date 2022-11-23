from django.core.management.base import BaseCommand

from expenses.defaults import CATEGORIES
from expenses.models import Category, Rule


class Command(BaseCommand):
    help = "Create starter categories and merchant rules (idempotent, keeps user edits)."

    def handle(self, *args, **options):
        if Category.objects.exists():
            self.stdout.write("Categories already exist, skipping.")
            return
        for name, (color, patterns) in CATEGORIES.items():
            category = Category.objects.create(name=name, color=color)
            Rule.objects.bulk_create(Rule(pattern=p, category=category) for p in patterns)
        self.stdout.write(self.style.SUCCESS(f"Created {len(CATEGORIES)} categories."))
