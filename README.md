# Expense Tracker

Import a bank statement CSV, get transactions sorted into categories automatically, and see where the money goes month by month.

**Stack:** Django 6 · Django REST Framework · PostgreSQL (SQLite locally) · React 19 + TypeScript + Vite · Docker Compose · pytest

## Features

- **CSV import** from a bank statement. A sample is in `sample_data/bank_statement_sample.csv` (3 months, 114 rows)
- **Auto categories** by merchant rules: `SILPO KYIV` goes to Groceries, `UKLON *TRIP` to Transport
- **Learns from you:** change the category of one transaction and tick "use it for this merchant", a rule is saved and all uncategorized transactions from that merchant are updated
- **Charts:** income vs spending for each month of the year, and a category breakdown of the selected month
- Search, "only uncategorized" filter, pagination

## How the import handles real bank files

Bank exports differ in every detail, so the parser (`expenses/csv_import.py`) is forgiving:

| Problem | What happens |
| --- | --- |
| `;` or `,` as delimiter | Detected with `csv.Sniffer` |
| Headers in English or Ukrainian (`Date` / `Дата операції`) | Matched by aliases |
| `03.11.2026 14:22:01`, `2026-11-03`, `03/11/2026` | All parsed |
| `-1 200,50`, `1,234.56`, unicode minus | All parsed into `Decimal` |
| UTF-8 with BOM or Windows-1251 | Both decoded |
| Same file imported twice | Nothing added the second time |
| Two identical coffees on one day | Both kept (row key includes its occurrence number) |
| Broken rows | Skipped and reported with line numbers, the rest is imported |

## Run with Docker

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- API: http://localhost:8000/api/

Starter categories and rules are created on start. Click "Import bank CSV" and pick `sample_data/bank_statement_sample.csv`.

## Run locally

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_categories
python manage.py runserver

cd frontend        # second terminal
npm install
npm run dev
```

## Tests

```bash
cd backend
pytest
```

32 tests: amount and date formats, encodings, duplicate handling, error reporting, "longest rule wins", learning a rule from a manual change, filters, monthly and category statistics, and a full import of the sample file.

## API

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/transactions/import/` | Multipart `file`. Returns `{ created, duplicates, errors[] }` |
| `GET` | `/api/transactions/` | `?month=YYYY-MM`, `?search=`, `?category=`, `?uncategorized=true`, `?kind=expense\|income` |
| `POST` | `/api/transactions/` | Add a cash transaction manually |
| `PATCH` | `/api/transactions/{id}/` | `{ category, remember }`, `remember` saves a merchant rule |
| `POST` | `/api/transactions/recategorize/` | Re-run rules on uncategorized transactions |
| `GET/POST` | `/api/categories/`, `/api/rules/` | Manage categories and rules |
| `GET` | `/api/stats/monthly/?year=` | 12 months of income, spending and net |
| `GET` | `/api/stats/categories/?year=&month=` | Spending by category with share in % |

## Design notes

- Money is `Decimal` end to end and goes over the API as strings, never floats.
- One signed `amount` column (negative = spending) keeps sums and filters simple.
- Rules are plain "description contains" patterns, sorted by length so `uber eats` wins over `uber`. Easy to explain to a user, and good enough for card statements, where the merchant name is in the description.
- Statistics are computed in the database with `TruncMonth` and conditional `Sum`, not in Python.

## With more time

- Users and accounts (several cards, each with its own statements)
- Per-bank import presets and a column-mapping step for unknown formats
- Budgets per category with a warning when a month goes over

## Author

Arsen Cheliada
