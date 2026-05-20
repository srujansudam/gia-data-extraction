"""Reusable load strategies for extraction-owned tables."""

from __future__ import annotations

from typing import Any

from data_extraction.models.table_registry import TableSpec
from data_extraction.validation.records import resolve_business_key


def load_records(
    spec: TableSpec,
    records: list[dict[str, Any]],
    db_session,
) -> tuple[int, int]:
    if spec.load_strategy == "upsert":
        return _upsert_records(spec, records, db_session)
    if spec.load_strategy == "insert_only":
        return _insert_only(spec, records, db_session)
    if spec.load_strategy == "snapshot_delete_reload":
        return _snapshot_delete_reload(spec, records, db_session)
    raise ValueError(f"Unsupported load strategy: {spec.load_strategy}")


def _upsert_records(
    spec: TableSpec,
    records: list[dict[str, Any]],
    db_session,
) -> tuple[int, int]:
    inserted = 0
    updated = 0
    for record in records:
        key = resolve_business_key(spec, record)
        if key is None:
            raise ValueError(f"Record missing business key for {spec.table_name}")

        key_columns, key_values = key
        filters = {
            column: value
            for column, value in zip(key_columns, key_values, strict=True)
        }
        existing = db_session.query(spec.model).filter_by(**filters).one_or_none()
        if existing:
            for column, value in record.items():
                if column != "id":
                    setattr(existing, column, value)
            updated += 1
        else:
            db_session.add(spec.model(**record))
            inserted += 1

    db_session.flush()
    return inserted, updated


def _insert_only(
    spec: TableSpec,
    records: list[dict[str, Any]],
    db_session,
) -> tuple[int, int]:
    for record in records:
        db_session.add(spec.model(**record))
    db_session.flush()
    return len(records), 0


def _snapshot_delete_reload(
    spec: TableSpec,
    records: list[dict[str, Any]],
    db_session,
) -> tuple[int, int]:
    if not spec.snapshot_column:
        raise ValueError(f"Snapshot strategy requires a snapshot column: {spec.table_name}")

    snapshot_values = {
        record[spec.snapshot_column]
        for record in records
        if spec.snapshot_column in record
    }
    if snapshot_values:
        snapshot_attr = getattr(spec.model, spec.snapshot_column)
        db_session.query(spec.model).filter(snapshot_attr.in_(snapshot_values)).delete(
            synchronize_session=False
        )

    for record in records:
        db_session.add(spec.model(**record))

    db_session.flush()
    return len(records), 0

