from decimal import Decimal

import pytest

from expenses.categorizer import Categorizer
from expenses.models import Category, Rule, Transaction

pytestmark = pytest.mark.django_db

STATEMENT = """Дата;Опис операції;Сума
03.11.2026 09:15:00;SILPO KYIV;-412,30
03.11.2026 18:40:00;UBER *TRIP;-150,00
05.11.2026 10:00:00;Заробітна плата;45 000,00
07.11.2026 12:00:00;NOVA POSHTA;-85,00
"""


def test_import_creates_and_categorizes(upload, groceries, transport):
    r = upload(STATEMENT)
    assert r.status_code == 201
    assert r.json() == {"created": 4, "duplicates": 0, "errors": []}
    by_desc = {t.description: t for t in Transaction.objects.all()}
    assert by_desc["SILPO KYIV"].category == groceries
    assert by_desc["UBER *TRIP"].category == transport
    assert by_desc["NOVA POSHTA"].category is None
    assert by_desc["Заробітна плата"].amount == Decimal("45000.00")


def test_reimport_is_idempotent(upload, groceries):
    upload(STATEMENT)
    r = upload(STATEMENT)
    assert r.status_code == 200
    assert r.json()["created"] == 0 and r.json()["duplicates"] == 4
    assert Transaction.objects.count() == 4


def test_identical_rows_in_one_file_are_kept(upload):
    two_coffees = "date,description,amount\n2026-11-03,AROMA KAVA,-65\n2026-11-03,AROMA KAVA,-65\n"
    assert upload(two_coffees).json()["created"] == 2
    assert upload(two_coffees).json()["created"] == 0


def test_bad_rows_reported_good_rows_imported(upload):
    text = "date,description,amount\n2026-11-03,OK,-10\nnot-a-date,X,-1\n2026-11-04,Y,abc\n2026-11-05,,-5\n"
    body = upload(text).json()
    assert body["created"] == 1
    assert [e["line"] for e in body["errors"]] == [3, 4, 5]


def test_cp1251_and_comma_delimiter(upload, groceries):
    text = "Дата,Опис,Сума\n03.11.2026,Сільпо Львів,-100\n"
    Rule.objects.create(pattern="сільпо", category=groceries)
    assert upload(text, encoding="cp1251").json()["created"] == 1
    assert Transaction.objects.get().category == groceries


@pytest.mark.parametrize(
    "text,message",
    [("", "empty"), ("foo;bar\n1;2\n", "missing columns")],
)
def test_import_rejects_bad_files(upload, text, message):
    r = upload(text)
    assert r.status_code == 400
    assert message in r.json()["detail"]


def test_import_without_file(api):
    assert api.post("/api/transactions/import/", {}, format="multipart").status_code == 400


def test_longest_rule_wins(db):
    transport = Category.objects.create(name="Transport")
    food = Category.objects.create(name="Food")
    rules = [Rule(pattern="uber", category=transport), Rule(pattern="uber eats", category=food)]
    categorizer = Categorizer(rules)
    assert categorizer.match("UBER EATS ORDER") == food
    assert categorizer.match("UBER TRIP") == transport
    assert categorizer.match("Something else") is None


def test_remember_creates_rule_and_applies_it(api, upload, groceries):
    upload(STATEMENT + "08.11.2026;NOVA POSHTA 22;-60\n")
    post = Category.objects.create(name="Delivery")
    tx = Transaction.objects.filter(description="NOVA POSHTA").get()
    r = api.patch(f"/api/transactions/{tx.id}/", {"category": post.id, "remember": True}, format="json")
    assert r.status_code == 200
    assert Rule.objects.filter(pattern="nova", category=post).exists()
    assert Transaction.objects.filter(category=post).count() == 2


def test_change_category_without_remember(api, upload, groceries):
    upload(STATEMENT)
    other = Category.objects.create(name="Other")
    tx = Transaction.objects.get(description="SILPO KYIV")
    api.patch(f"/api/transactions/{tx.id}/", {"category": other.id}, format="json")
    assert Rule.objects.count() == 1


def test_filters(api, upload, groceries):
    upload(STATEMENT + "02.10.2026;SILPO;-50\n")
    assert api.get("/api/transactions/?month=2026-11").json()["count"] == 4
    assert api.get("/api/transactions/?kind=income").json()["count"] == 1
    assert api.get("/api/transactions/?uncategorized=true").json()["count"] == 3
    assert api.get(f"/api/transactions/?category={groceries.id}").json()["count"] == 2
    assert api.get("/api/transactions/?search=uber").json()["count"] == 1
    assert api.get("/api/transactions/?month=2026-13").status_code == 400


def test_monthly_stats(api, upload):
    upload(STATEMENT + "02.10.2026;SILPO;-50,50\n")
    months = {m["month"]: m for m in api.get("/api/stats/monthly/?year=2026").json()}
    assert len(months) == 12
    assert months["2026-11"] == {"month": "2026-11", "income": "45000.00", "expense": "647.30", "net": "44352.70"}
    assert months["2026-10"]["expense"] == "50.50"
    assert months["2026-01"]["expense"] == "0.00"


def test_category_stats(api, upload, groceries, transport):
    upload(STATEMENT)
    rows = api.get("/api/stats/categories/?year=2026&month=11").json()
    assert [r["name"] for r in rows] == ["Groceries", "Transport", "Uncategorized"]
    assert rows[0]["total"] == "412.30"
    assert sum(r["share"] for r in rows) == pytest.approx(100, abs=0.2)
    assert api.get("/api/stats/categories/?month=14").status_code == 400


def test_manual_transaction_validation(api):
    assert api.post("/api/transactions/", {"date": "2026-11-01", "description": "Cash", "amount": "0"}).status_code == 400
    r = api.post("/api/transactions/", {"date": "2026-11-01", "description": "Cash", "amount": "-20"})
    assert r.status_code == 201


def test_rule_validation(api, groceries):
    r = api.post("/api/rules/", {"pattern": "ab", "category": groceries.id})
    assert r.status_code == 400
    r = api.post("/api/rules/", {"pattern": "  NOVUS ", "category": groceries.id})
    assert r.json()["pattern"] == "novus"


def test_seed_command_and_sample_file(upload):
    from pathlib import Path

    from django.core.management import call_command

    call_command("seed_categories")
    call_command("seed_categories")  # second run is a no-op
    assert Category.objects.count() == 9
    sample = Path(__file__).resolve().parents[3] / "sample_data" / "bank_statement_sample.csv"
    body = upload(sample.read_text(encoding="utf-8")).json()
    assert body["errors"] == [] and body["created"] == 114
    categorized = Transaction.objects.filter(category__isnull=False).count()
    assert categorized / Transaction.objects.count() > 0.8
