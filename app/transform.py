"""Transform: small, composable cleaning steps for messy tabular data.

Each function takes a DataFrame and returns a new one, so steps can be
chained in any order — the code version of a visual data-prep flow.
"""

from __future__ import annotations

import re

import pandas as pd


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """' Order Date ' / 'Unit Price' -> 'order_date' / 'unit_price'."""
    out = df.copy()
    out.columns = [
        re.sub(r"_+", "_", re.sub(r"[^0-9a-z]+", "_", str(c).strip().lower())).strip("_")
        for c in out.columns
    ]
    return out


def rename_columns(df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    """Rename columns using an explicit {old_name: new_name} mapping.

    The code version of a visual "Rename" step: useful after
    normalize_columns() when a source file's names are technically clean
    but not the names downstream code expects, e.g.
    rename_columns(df, {"qty": "quantity", "amt": "amount"}).
    Raises ValueError for an empty mapping, a source column that does
    not exist, or a target name that would collide with an existing
    column that is not itself being renamed.
    """
    if not mapping:
        raise ValueError("mapping must not be empty")
    for old in mapping:
        if old not in df.columns:
            raise ValueError(f"unknown column: {old}")
    targets = list(mapping.values())
    if len(set(targets)) != len(targets):
        raise ValueError("duplicate target column in mapping")
    collisions = [name for name in targets
                  if name in df.columns and name not in mapping]
    if collisions:
        raise ValueError(f"target column already exists: {collisions[0]}")
    return df.rename(columns=mapping)


def strip_strings(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        if pd.api.types.is_string_dtype(out[col]) or out[col].dtype == object:
            out[col] = out[col].map(lambda v: v.strip() if isinstance(v, str) else v)
    return out


def drop_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    return df.drop_duplicates().reset_index(drop=True)


def fill_missing(df: pd.DataFrame, defaults: dict | None = None) -> pd.DataFrame:
    """Fill NaNs per-column from `defaults`; numeric columns default to 0."""
    out = df.copy()
    defaults = defaults or {}
    for col in out.columns:
        if col in defaults:
            out[col] = out[col].fillna(defaults[col])
        elif pd.api.types.is_numeric_dtype(out[col]):
            out[col] = out[col].fillna(0)
    return out


def coerce_numeric(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Convert columns to numbers; unparseable values become NaN."""
    out = df.copy()
    for col in columns:
        if col not in out.columns:
            raise ValueError(f"unknown column: {col}")
        out[col] = pd.to_numeric(out[col], errors="coerce")
    return out


def parse_dates(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    out = df.copy()
    for col in columns:
        if col not in out.columns:
            raise ValueError(f"unknown column: {col}")
        out[col] = pd.to_datetime(out[col], errors="coerce")
    return out


def filter_rows(df: pd.DataFrame, column: str, minimum=None, maximum=None) -> pd.DataFrame:
    if column not in df.columns:
        raise ValueError(f"unknown column: {column}")
    out = df
    if minimum is not None:
        out = out[out[column] >= minimum]
    if maximum is not None:
        out = out[out[column] <= maximum]
    return out.reset_index(drop=True)


def add_column(df: pd.DataFrame, name: str, fn) -> pd.DataFrame:
    """Add a derived column; fn receives the DataFrame and returns a Series."""
    out = df.copy()
    out[name] = fn(out)
    return out


_AGGREGATIONS = {"sum", "mean", "min", "max", "count"}


def aggregate(df: pd.DataFrame, by: str, metrics: dict[str, str]) -> pd.DataFrame:
    """Group rows by one column and summarize numeric columns.

    The code version of a visual "Summarize" step: metrics maps a column
    name to one of sum/mean/min/max/count, e.g.
    aggregate(sales, "region", {"revenue": "sum", "quantity": "mean"}).
    Groups come back sorted by the group key, one row per group.
    """
    if by not in df.columns:
        raise ValueError(f"unknown column: {by}")
    if not metrics:
        raise ValueError("metrics must not be empty")
    for column, how in metrics.items():
        if column not in df.columns:
            raise ValueError(f"unknown column: {column}")
        if how not in _AGGREGATIONS:
            raise ValueError(f"unknown aggregation: {how}")
    grouped = df.groupby(by, as_index=False, sort=True).agg(metrics)
    return grouped.reset_index(drop=True)


_JOIN_HOWS = {"inner", "left", "right", "outer"}


def join_tables(df: pd.DataFrame, other: pd.DataFrame, on: str,
                how: str = "inner") -> pd.DataFrame:
    """Join two tables on a shared key column.

    The code version of a visual "Join" tool: enrich rows with columns
    from a lookup table, e.g. join sales to a products table on
    "product_id" to attach each product's category. ``how`` is one of
    inner (only matching keys), left (keep every left row), right, or
    outer. Raises ValueError for an unknown join type or a key column
    missing from either table.
    """
    if how not in _JOIN_HOWS:
        raise ValueError(f"unknown join type: {how}")
    if on not in df.columns:
        raise ValueError(f"unknown column: {on}")
    if on not in other.columns:
        raise ValueError(f"unknown column in other table: {on}")
    return df.merge(other, on=on, how=how).reset_index(drop=True)
