import os
import sqlite3

import pandas as pd
import pytest

from app import transform as t
from app.cli import DEFAULT_STEPS
from app.extract import extract
from app.load import load, to_sqlite
from app.pipeline import ETLPipeline, run_pipeline

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "sample_sales.csv")


def messy():
    return pd.DataFrame({
        " Order Date ": ["2026-01-03", "2026-01-04"],
        "Unit Price": ["9.99", "oops"],
        "Qty": [2, None],
    })


def test_normalize_columns_and_strip():
    df = t.strip_strings(t.normalize_columns(messy()))
    assert list(df.columns) == ["order_date", "unit_price", "qty"]


def test_coerce_numeric_and_fill_missing():
    df = t.normalize_columns(messy())
    df = t.coerce_numeric(df, ["unit_price"])
    assert pd.isna(df.loc[1, "unit_price"])
    df = t.fill_missing(df)
    assert df.loc[1, "unit_price"] == 0 and df.loc[1, "qty"] == 0


def test_coerce_unknown_column_raises():
    with pytest.raises(ValueError):
        t.coerce_numeric(messy(), ["nope"])


def test_extract_rejects_unknown_type(tmp_path):
    p = tmp_path / "x.txt"
    p.write_text("hi")
    with pytest.raises(ValueError):
        extract(str(p))


def test_pipeline_dedupes_and_summarizes():
    df = pd.DataFrame({"a": [1, 1, 2]})
    out, summary = ETLPipeline([t.drop_duplicates]).run(df)
    assert len(out) == 2
    assert summary == {"rows_in": 3, "rows_out": 2, "rows_dropped": 1, "columns": ["a"]}


def test_filter_and_add_column():
    df = pd.DataFrame({"price": [5.0, 15.0, 25.0], "qty": [2, 1, 1]})
    out = t.filter_rows(df, "price", minimum=10)
    out = t.add_column(out, "total", lambda d: d["price"] * d["qty"])
    assert list(out["total"]) == [15.0, 25.0]


def test_load_to_sqlite_roundtrip(tmp_path):
    db = str(tmp_path / "out.db")
    assert to_sqlite(pd.DataFrame({"a": [1, 2]}), db, table="t1") == 2
    with sqlite3.connect(db) as conn:
        rows = conn.execute("SELECT a FROM t1 ORDER BY a").fetchall()
    assert rows == [(1,), (2,)]


def test_full_pipeline_on_sample(tmp_path):
    dest = str(tmp_path / "clean.db")
    summary = run_pipeline(DATA, dest, steps=DEFAULT_STEPS, table="sales")
    # 6 raw rows, one exact duplicate removed.
    assert summary["rows_in"] == 6 and summary["rows_out"] == 5
    assert "revenue" in summary["columns"]
    with sqlite3.connect(dest) as conn:
        revenue = dict(conn.execute("SELECT order_id, revenue FROM sales").fetchall())
    assert revenue[1] == pytest.approx(19.98)
    assert revenue[3] == 0  # missing quantity filled with 0
    # load() dispatch rejects unknown destinations
    with pytest.raises(ValueError):
        load(pd.DataFrame({"a": [1]}), str(tmp_path / "x.xml"))


def test_rename_columns():
    df = pd.DataFrame({"qty": [1, 2], "amt": [9.5, 4.0], "region": ["west", "east"]})
    out = t.rename_columns(df, {"qty": "quantity", "amt": "amount"})
    assert list(out.columns) == ["quantity", "amount", "region"]
    assert list(out["quantity"]) == [1, 2]
    # original frame is untouched
    assert list(df.columns) == ["qty", "amt", "region"]
    # swapping two names is allowed (neither target is a true collision)
    swapped = t.rename_columns(df, {"qty": "amt", "amt": "qty"})
    assert list(swapped.columns) == ["amt", "qty", "region"]
    with pytest.raises(ValueError):
        t.rename_columns(df, {"nope": "x"})
    with pytest.raises(ValueError):
        t.rename_columns(df, {})
    with pytest.raises(ValueError):
        t.rename_columns(df, {"qty": "region"})
    with pytest.raises(ValueError):
        t.rename_columns(df, {"qty": "amount", "amt": "amount"})


def test_aggregate_groups_and_summarizes():
    df = pd.DataFrame({
        "region": ["west", "east", "west", "east", "west"],
        "revenue": [10.0, 5.0, 30.0, 15.0, 20.0],
        "quantity": [1, 2, 3, 4, 5],
    })
    out = t.aggregate(df, "region", {"revenue": "sum", "quantity": "mean"})
    assert list(out["region"]) == ["east", "west"]  # sorted by group key
    assert list(out["revenue"]) == [20.0, 60.0]
    assert list(out["quantity"]) == [3.0, 3.0]
    with pytest.raises(ValueError):
        t.aggregate(df, "region", {"revenue": "median"})
    with pytest.raises(ValueError):
        t.aggregate(df, "nope", {"revenue": "sum"})
    with pytest.raises(ValueError):
        t.aggregate(df, "region", {})


def test_join_tables_enriches_rows():
    sales = pd.DataFrame({
        "order_id": [1, 2, 3],
        "product_id": [10, 20, 99],
        "quantity": [2, 1, 5],
    })
    products = pd.DataFrame({
        "product_id": [10, 20],
        "category": ["books", "games"],
    })
    inner = t.join_tables(sales, products, "product_id")
    assert list(inner["order_id"]) == [1, 2]  # unmatched product 99 dropped
    assert list(inner["category"]) == ["books", "games"]
    left = t.join_tables(sales, products, "product_id", how="left")
    assert list(left["order_id"]) == [1, 2, 3]
    assert pd.isna(left.loc[2, "category"])  # no lookup row for product 99
    with pytest.raises(ValueError):
        t.join_tables(sales, products, "product_id", how="cross")
    with pytest.raises(ValueError):
        t.join_tables(sales, products, "nope")
    with pytest.raises(ValueError):
        t.join_tables(sales, pd.DataFrame({"id": [10]}), "product_id")
