"""Command line: clean the bundled sample (or any CSV/JSON) end to end.

    python -m app.cli [source] [destination]

Defaults: data/sample_sales.csv -> cleaned_sales.db (SQLite table 'sales').
The built-in recipe normalizes column names, strips whitespace, drops
duplicate rows, coerces quantity/unit_price to numbers, parses order_date,
fills missing numbers with 0, and adds a revenue column.
"""

from __future__ import annotations

import os
import sys

from app import transform as t
from app.pipeline import run_pipeline

DEFAULT_STEPS = [
    t.normalize_columns,
    t.strip_strings,
    t.drop_duplicates,
    lambda df: t.coerce_numeric(df, ["quantity", "unit_price"]),
    lambda df: t.parse_dates(df, ["order_date"]),
    t.fill_missing,
    lambda df: t.add_column(df, "revenue", lambda d: d["quantity"] * d["unit_price"]),
]


def main(argv: list[str] | None = None) -> dict:
    argv = sys.argv[1:] if argv is None else argv
    base = os.path.join(os.path.dirname(__file__), "..")
    source = argv[0] if len(argv) > 0 else os.path.join(base, "data", "sample_sales.csv")
    destination = argv[1] if len(argv) > 1 else os.path.join(base, "cleaned_sales.db")
    summary = run_pipeline(source, destination, steps=DEFAULT_STEPS, table="sales")
    print(summary)
    return summary


if __name__ == "__main__":
    main()
