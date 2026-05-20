"""Reusable normalization for manual file ingestion."""

from __future__ import annotations

import re
from typing import Any

import pandas as pd


def normalize_column_name(column_name: Any) -> str:
    """Normalize source headers for matching while preserving target names elsewhere."""

    cleaned = str(column_name).strip().lower()
    cleaned = re.sub(r"[^a-z0-9]+", "_", cleaned)
    return cleaned.strip("_")


def normalize_mapping_keys(column_mappings: dict[str, str]) -> dict[str, str]:
    return {
        normalize_column_name(source_column): target_column
        for source_column, target_column in column_mappings.items()
    }


def normalize_dataframe_values(frame: pd.DataFrame) -> pd.DataFrame:
    normalized = frame.copy()
    normalized.columns = [str(column).strip() for column in normalized.columns]
    normalized = normalized.where(pd.notna(normalized), None)

    for column in normalized.columns:
        normalized[column] = normalized[column].map(_normalize_value)

    return normalized


def _normalize_value(value: Any) -> Any:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped == "":
            return None
        return stripped
    return value

