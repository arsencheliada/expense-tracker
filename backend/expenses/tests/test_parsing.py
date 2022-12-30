from datetime import date
from decimal import Decimal

import pytest

from expenses.csv_import import parse_amount, parse_date
from expenses.merchant import merchant_key


@pytest.mark.parametrize(
    "raw,expected",
    [("-120.50", "-120.50"), ("-120,50", "-120.50"), ("45 000,00", "45000.00"),
     ("1,234.56", "1234.56"), ("− 99", "-99.00"), ("-1 200,5", "-1200.50")],
)
def test_parse_amount(raw, expected):
    assert parse_amount(raw) == Decimal(expected)


@pytest.mark.parametrize("raw", ["abc", "", "0", "0,00"])
def test_parse_amount_rejects(raw):
    with pytest.raises(ValueError):
        parse_amount(raw)


@pytest.mark.parametrize("raw", ["2026-11-03", "03.11.2026", "03.11.2026 14:22:01", "03/11/2026"])
def test_parse_date(raw):
    assert parse_date(raw) == date(2026, 11, 3)


def test_merchant_key():
    assert merchant_key("SILPO #1234 KYIV") == "silpo"
    assert merchant_key("UBER *TRIP 5521") == "uber"
    assert merchant_key("АТБ-МАРКЕТ 0412") == "атб"
    with pytest.raises(ValueError):
        merchant_key("#12 34")
