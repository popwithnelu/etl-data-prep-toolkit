"""Pipeline: chain extract -> transform steps -> load, with a run summary."""

from __future__ import annotations

import pandas as pd

from app import extract as extract_mod
from app import load as load_mod


class ETLPipeline:
    """Apply an ordered list of transform callables to a DataFrame."""

    def __init__(self, steps: list | None = None):
        self.steps = list(steps or [])

    def add(self, step) -> "ETLPipeline":
        self.steps.append(step)
        return self

    def run(self, df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
        rows_in = len(df)
        for step in self.steps:
            df = step(df)
        summary = {
            "rows_in": rows_in,
            "rows_out": len(df),
            "rows_dropped": rows_in - len(df),
            "columns": list(df.columns),
        }
        return df, summary


def run_pipeline(source: str, destination: str, steps: list | None = None,
                 table: str = "cleaned") -> dict:
    """Extract from source, transform, load to destination; return summary."""
    df = extract_mod.extract(source)
    cleaned, summary = ETLPipeline(steps).run(df)
    load_mod.load(cleaned, destination, table=table)
    summary["source"] = source
    summary["destination"] = destination
    return summary
