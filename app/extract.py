"""Extract: read raw tabular data from CSV or JSON files into a DataFrame."""

from __future__ import annotations

import os

import pandas as pd


def read_csv(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    return pd.read_csv(path)


def read_json(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    return pd.read_json(path)


def extract(path: str) -> pd.DataFrame:
    """Read a .csv or .json file based on its extension."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        return read_csv(path)
    if ext == ".json":
        return read_json(path)
    raise ValueError(f"unsupported file type: {ext or path!r} (use .csv or .json)")
