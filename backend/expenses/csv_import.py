"""Parse bank statement CSVs. Banks disagree on everything, so the parser is forgiving:
delimiter is sniffed, headers are matched by aliases (EN/UA), dates and amounts accept common formats."""

import csv
import hashlib
import io
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.db import transaction as db_transaction

from .categorizer import Categorizer
from .models import Transaction

HEADER_ALIASES = {
    "date": {"date", "дата", "дата операції", "transaction date", "booking date"},
    "description": {"description", "опис", "опис операції", "details", "призначення", "merchant"},
    "amount": {"amount", "сума", "сума в валюті картки", "sum", "сума операції"},
}
DATE_FORMATS = ("%Y-%m-%d", "%d.%m.%Y", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S")
MAX_ROWS = 10_000


class CsvFormatError(ValueError):
    pass


@dataclass
class ImportResult:
    created: int = 0
    duplicates: int = 0
    errors: list[dict] = field(default_factory=list)


def parse_date(raw: str) -> date:
    raw = raw.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"unknown date format: {raw!r}")


def parse_amount(raw: str) -> Decimal:
    cleaned = raw.strip().replace(" ", "").replace(" ", "").replace("−", "-")
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(",", "")  # 1,234.56
    else:
        cleaned = cleaned.replace(",", ".")  # 1234,56
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        raise ValueError(f"not a number: {raw!r}") from None
    if value == 0:
        raise ValueError("amount is zero")
    return value.quantize(Decimal("0.01"))


def _map_headers(headers: list[str]) -> dict[str, int]:
    normalized = [h.strip().lower().lstrip("﻿") for h in headers]
    mapping = {}
    for key, aliases in HEADER_ALIASES.items():
        for i, h in enumerate(normalized):
            if h in aliases:
                mapping[key] = i
                break
    missing = sorted(set(HEADER_ALIASES) - set(mapping))
    if missing:
        raise CsvFormatError(f"missing columns: {', '.join(missing)}. Found: {', '.join(headers)}")
    return mapping


def _decode(data: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1251"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise CsvFormatError("file is not UTF-8 or Windows-1251 text")


def import_csv(data: bytes) -> ImportResult:
    text = _decode(data)
    if not text.strip():
        raise CsvFormatError("file is empty")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(io.StringIO(text), dialect))
    if len(rows) > MAX_ROWS + 1:
        raise CsvFormatError(f"too many rows (max {MAX_ROWS})")
    columns = _map_headers(rows[0])

    result = ImportResult()
    categorizer = Categorizer.from_db()
    seen: dict[str, int] = {}
    to_create: list[Transaction] = []

    for line_no, row in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in row):
            continue
        try:
            tx_date = parse_date(row[columns["date"]])
            amount = parse_amount(row[columns["amount"]])
            description = row[columns["description"]].strip()[:255]
            if not description:
                raise ValueError("empty description")
        except (ValueError, IndexError) as exc:
            result.errors.append({"line": line_no, "error": str(exc) or "missing cell"})
            continue

        # Two identical coffees on the same day are two transactions, so the key includes
        # how many times this exact row has appeared in the file so far.
        base = f"{tx_date}|{description.lower()}|{amount}"
        seen[base] = seen.get(base, 0) + 1
        key = hashlib.sha256(f"{base}|{seen[base]}".encode()).hexdigest()
        to_create.append(
            Transaction(
                date=tx_date, description=description, amount=amount,
                category=categorizer.match(description), import_key=key,
            )
        )

    with db_transaction.atomic():
        existing = set(
            Transaction.objects.filter(import_key__in=[t.import_key for t in to_create])
            .values_list("import_key", flat=True)
        )
        fresh = [t for t in to_create if t.import_key not in existing]
        Transaction.objects.bulk_create(fresh)
    result.created = len(fresh)
    result.duplicates = len(to_create) - len(fresh)
    return result
