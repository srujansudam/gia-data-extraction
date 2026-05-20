"""Generic manual Excel/CSV-to-target-table transformer."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

import pandas as pd

from data_extraction.config.manual_sources import ManualFileSource
from data_extraction.models.table_registry import get_table_spec
from data_extraction.transforms.normalization import (
    normalize_column_name,
    normalize_dataframe_values,
    normalize_mapping_keys,
)


LOGGER = logging.getLogger(__name__)


class ExcelToTableTransformer:
    """Apply manual source config and emit target-table shaped records."""

    def transform(self, frame: pd.DataFrame, source: ManualFileSource) -> list[dict[str, Any]]:
        if not source.target_table:
            raise ValueError(f"Manual source has no target table: {source.source_name}")
        spec = get_table_spec(source.target_table)
        normalized_frame = normalize_dataframe_values(frame)
        mappings = normalize_mapping_keys(source.column_mappings or {})
        mapped_records: list[dict[str, Any]] = []

        for raw_record in normalized_frame.to_dict(orient="records"):
            target_record: dict[str, Any] = {}
            unmapped_columns: list[str] = []

            for source_column, value in raw_record.items():
                target_column = mappings.get(normalize_column_name(source_column))
                if target_column:
                    target_record[target_column] = value
                else:
                    unmapped_columns.append(str(source_column))

            for target_column, default_value in (source.default_values or {}).items():
                target_record.setdefault(target_column, default_value)

            _apply_date_format_hints(target_record, source.date_format_hints or {})

            if source.unexpected_columns == "log" and unmapped_columns:
                LOGGER.warning(
                    "Ignoring unmapped source columns for %s/%s: %s",
                    source.source_name,
                    source.target_table,
                    ", ".join(sorted(unmapped_columns)),
                )

            allowed_columns = set(spec.expected_columns)
            mapped_records.append(
                {
                    column: value
                    for column, value in target_record.items()
                    if column in allowed_columns
                }
            )

        return mapped_records


def _apply_date_format_hints(
    record: dict[str, Any],
    date_format_hints: dict[str, str],
) -> None:
    for target_column, date_format in date_format_hints.items():
        value = record.get(target_column)
        if value is None or not isinstance(value, str):
            continue
        record[target_column] = datetime.strptime(value, date_format)
