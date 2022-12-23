import pytest
from rest_framework.test import APIClient

from expenses.models import Category, Rule


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def groceries(db):
    category = Category.objects.create(name="Groceries", color="#22c55e")
    Rule.objects.create(pattern="silpo", category=category)
    return category


@pytest.fixture
def transport(db):
    category = Category.objects.create(name="Transport", color="#3b82f6")
    Rule.objects.create(pattern="uber", category=category)
    return category


@pytest.fixture
def upload(api):
    def _upload(text: str, encoding: str = "utf-8"):
        from django.core.files.uploadedfile import SimpleUploadedFile

        f = SimpleUploadedFile("statement.csv", text.encode(encoding), content_type="text/csv")
        return api.post("/api/transactions/import/", {"file": f}, format="multipart")

    return _upload
