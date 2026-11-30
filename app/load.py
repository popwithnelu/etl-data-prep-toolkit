"""Load: write a cleaned DataFrame to CSV, JSON, or a SQLite table."""

from __future__ import annotations

import os
import sqlite3

import pandas as pd


def to_csv(df: pd.DataFrame, path: str) -> str:
    df.to_csv(path, index=False)
    return path


def to_json(df: pd.DataFrame, path: str) -> str:
    df.to_json(path, orient="records", indent=2, date_format="iso")
    return path


def to_sqlite(df: pd.DataFrame, db_path: str, table: str = "cleaned") -> int:
    """Replace `table` in the SQLite database at db_path; returns row count."""
    with sqlite3.connect(db_path) as conn:
        df.to_sql(table, conn, if_exists="replace", index=False)
    return len(df)


def load(df: pd.DataFrame, destination: str, table: str = "cleaned") -> str:
    """Dispatch on extension: .csv, .json, or .db/.sqlite (SQLite)."""
    ext = os.path.splitext(destination)[1].lower()
    if ext == ".csv":
        return to_csv(df, destination)
    if ext == ".json":
        return to_json(df, destination)
    if ext in (".db", ".sqlite", ".sqlite3"):
        to_sqlite(df, destination, table=table)
        return destination
    raise ValueError(f"unsupported destination type: {ext or destination!r}")
