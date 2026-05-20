"""Record validation for target-table loading."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
import logging
import math
from typing import Any, Iterable

from data_extraction.models.table_registry import TableSpec, get_table_spec
from data_extraction.validation.result import (
    RejectedRecord,
    ValidationError,
    ValidationResult,
)


LOGGER = logging.getLogger(__name__)


def validate_records(
    table_name: str,
    records: Any,
    *,
    unexpected_columns: str = "ignore",
) -> ValidationResult:
    """Validate and normalize records for one extraction-owned target table."""

    spec = get_table_spec(table_name)
    raw_records = normalize_records(records)
    errors_by_row: dict[int, list[ValidationError]] = defaultdict(list)
    normalized_records: list[dict[str, Any]] = []

    for row_index, raw_record in enumerate(raw_records):
        record = dict(raw_record)
        _validate_columns(spec, row_index, record, errors_by_row, unexpected_columns)
        _validate_required_columns(spec, row_index, record, errors_by_row)
        _normalize_dates(spec, row_index, record, errors_by_row)
        _normalize_numbers(spec, row_index, record, errors_by_row)
        _remove_unexpected_columns(spec, record)
        normalized_records.append(record)

    _detect_duplicate_business_keys(spec, normalized_records, errors_by_row)

    valid_records: list[dict[str, Any]] = []
    rejected_records: list[RejectedRecord] = []
    all_errors: list[ValidationError] = []

    for row_index, record in enumerate(normalized_records):
        row_errors = tuple(errors_by_row.get(row_index, ()))
        if row_errors:
            rejected_records.append(
                RejectedRecord(row_index=row_index, record=record, errors=row_errors)
            )
            all_errors.extend(row_errors)
        else:
            valid_records.append(record)

    return ValidationResult(
        valid_records=valid_records,
        rejected_records=rejected_records,
        errors=all_errors,
    )


def normalize_records(records: Any) -> list[dict[str, Any]]:
    if records is None:
        return []

    if hasattr(records, "to_dict"):
        return [dict(row) for row in records.to_dict(orient="records")]

    if isinstance(records, dict):
        return [dict(records)]

    if isinstance(records, Iterable) and not isinstance(records, (str, bytes)):
        return [dict(row) for row in records]

    raise TypeError("records must be a pandas DataFrame, dict, or iterable of dictionaries")


def resolve_business_key(
    spec: TableSpec,
    record: dict[str, Any],
) -> tuple[tuple[str, ...], tuple[Any, ...]] | None:
    for business_key in spec.business_keys:
        values = tuple(record.get(column) for column in business_key)
        if all(not _is_missing(value) for value in values):
            return business_key, values
    return None


def _validate_columns(
    spec: TableSpec,
    row_index: int,
    record: dict[str, Any],
    errors_by_row: dict[int, list[ValidationError]],
    unexpected_columns: str,
) -> None:
    expected = set(spec.expected_columns)
    unexpected = sorted(set(record) - expected)
    if unexpected_columns == "log":
        for column in unexpected:
            LOGGER.warning("Ignoring unexpected column for %s: %s", spec.table_name, column)
    if unexpected_columns == "error":
        for column in unexpected:
            errors_by_row[row_index].append(
                ValidationError(
                    row_index=row_index,
                    column=column,
                    code="unexpected_column",
                    message=f"Unexpected column for {spec.table_name}: {column}",
                )
            )


def _validate_required_columns(
    spec: TableSpec,
    row_index: int,
    record: dict[str, Any],
    errors_by_row: dict[int, list[ValidationError]],
) -> None:
    for column in spec.required_columns:
        if column not in record:
            errors_by_row[row_index].append(
                ValidationError(
                    row_index=row_index,
                    column=column,
                    code="missing_required_column",
                    message=f"Missing required column: {column}",
                )
            )
        elif _is_missing(record[column]):
            errors_by_row[row_index].append(
                ValidationError(
                    row_index=row_index,
                    column=column,
                    code="null_required_column",
                    message=f"Required column is null: {column}",
                )
            )


def _normalize_dates(
    spec: TableSpec,
    row_index: int,
    record: dict[str, Any],
    errors_by_row: dict[int, list[ValidationError]],
) -> None:
    for column in spec.date_columns:
        if column not in record or _is_missing(record[column]):
            continue
        try:
            record[column] = _parse_datetime(record[column])
        except (TypeError, ValueError) as exc:
            errors_by_row[row_index].append(
                ValidationError(
                    row_index=row_index,
                    column=column,
                    code="invalid_date",
                    message=f"Invalid date value for {column}: {exc}",
                )
            )


def _normalize_numbers(
    spec: TableSpec,
    row_index: int,
    record: dict[str, Any],
    errors_by_row: dict[int, list[ValidationError]],
) -> None:
    for column in spec.numeric_columns:
        if column not in record or _is_missing(record[column]):
            continue
        try:
            record[column] = _parse_number(record[column])
        except (TypeError, ValueError) as exc:
            errors_by_row[row_index].append(
                ValidationError(
                    row_index=row_index,
                    column=column,
                    code="invalid_number",
                    message=f"Invalid numeric value for {column}: {exc}",
                )
            )


def _detect_duplicate_business_keys(
    spec: TableSpec,
    records: list[dict[str, Any]],
    errors_by_row: dict[int, list[ValidationError]],
) -> None:
    seen: dict[tuple[tuple[str, ...], tuple[Any, ...]], int] = {}
    for row_index, record in enumerate(records):
        resolved_key = resolve_business_key(spec, record)
        if resolved_key is None:
            if spec.business_keys:
                errors_by_row[row_index].append(
                    ValidationError(
                        row_index=row_index,
                        column=None,
                        code="missing_business_key",
                        message=(
                            "Record does not contain a complete business key for "
                            f"{spec.table_name}."
                        ),
                    )
                )
            continue

        if resolved_key in seen:
            first_row = seen[resolved_key]
            key_name = ",".join(resolved_key[0])
            errors_by_row[row_index].append(
                ValidationError(
                    row_index=row_index,
                    column=key_name,
                    code="duplicate_business_key",
                    message=f"Duplicate business key also found at row {first_row}.",
                )
            )
        else:
            seen[resolved_key] = row_index


def _remove_unexpected_columns(spec: TableSpec, record: dict[str, Any]) -> None:
    expected = set(spec.expected_columns)
    for column in tuple(record):
        if column not in expected:
            del record[column]


def _parse_datetime(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value.replace(microsecond=0)
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("empty string")
        return datetime.fromisoformat(cleaned).replace(microsecond=0)
    raise TypeError(f"unsupported type {type(value).__name__}")


def _parse_number(value: Any) -> int | float:
    if isinstance(value, bool):
        raise TypeError("boolean is not a numeric extraction value")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isnan(value):
            raise ValueError("NaN")
        return value
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "")
        if not cleaned:
            raise ValueError("empty string")
        parsed = float(cleaned)
        if parsed.is_integer():
            return int(parsed)
        return parsed
    raise TypeError(f"unsupported type {type(value).__name__}")


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and not value.strip():
        return True
    try:
        return bool(value != value)
    except Exception:
        return False
