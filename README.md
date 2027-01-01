# ETL Data Prep Toolkit

A small Extract–Transform–Load toolkit in Python: pull raw tabular data
from files, clean and reshape it with composable steps, and load the
result into a file or a database — the data-prep workflow that visual
tools do with drag-and-drop, done in code.

## Features

- **Extract** — read `.csv` and `.json` files into pandas DataFrames
  (`app/extract.py`)
- **Transform** — small chainable cleaning steps (`app/transform.py`):
  normalize column names (`Order Date ` → `order_date`), rename columns
  with an explicit mapping (`rename_columns(df, {"qty": "quantity"})`,
  with checks for unknown, duplicate, or colliding target names),
  strip whitespace,
  drop duplicates, fill missing values, coerce columns to numbers, parse
  dates, filter rows by range, add derived columns, group-and-summarize
  with `aggregate(df, "region", {"revenue": "sum", "quantity": "mean"})`
  (sum / mean / min / max / count, groups sorted by key), and join two
  tables on a shared key with
  `join_tables(sales, products, "product_id", how="left")`
  (inner / left / right / outer, so rows can be enriched from a lookup
  table)
- **Load** — write the cleaned data to CSV, JSON, or a SQLite table
  (`app/load.py`)
- **Pipeline** — run extract → transforms → load in one call and get a
  summary (rows in / out / dropped, final columns) (`app/pipeline.py`)
- **Sample data** — a deliberately messy sales CSV in `data/` (duplicate
  row, padded names, a missing quantity) that the built-in recipe cleans

## Tech stack

Python, pandas, SQLite (standard library).

## Run

```bash
pip install -r requirements.txt

# Clean the bundled sample into a SQLite database (table: sales)
python -m app.cli

# Or clean your own file into CSV / JSON / SQLite
python -m app.cli raw_orders.csv cleaned_orders.csv
python -m app.cli raw_orders.csv cleaned.db
```

Use it as a library:

```python
from app import transform as t
from app.pipeline import run_pipeline

summary = run_pipeline(
    "data/sample_sales.csv", "clean.db",
    steps=[
        t.normalize_columns, t.strip_strings, t.drop_duplicates,
        lambda df: t.coerce_numeric(df, ["quantity", "unit_price"]),
        lambda df: t.parse_dates(df, ["order_date"]),
        t.fill_missing,
        lambda df: t.add_column(df, "revenue",
                                lambda d: d["quantity"] * d["unit_price"]),
    ],
    table="sales",
)
print(summary)
# {'rows_in': 6, 'rows_out': 5, 'rows_dropped': 1, 'columns': [...], ...}
```

## Tests

```bash
python -m pytest   # fully offline
```

## Project structure

```
app/ (extract, transform, load, pipeline, cli) · data/sample_sales.csv · tests/test_etl.py
```

MIT License — see LICENSE.
