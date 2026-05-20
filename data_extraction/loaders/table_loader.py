"""Public table loading API."""

from __future__ import annotations

import logging
from typing import Any

from data_extraction.config.settings import ExtractionConfig
from data_extraction.models.table_registry import get_table_spec
from data_extraction.loaders.result import LoadResult
from data_extraction.loaders.strategies import load_records
from data_extraction.validation import validate_records, write_rejected_records
from data_extraction.validation.records import normalize_records


LOGGER = logging.getLogger(__name__)


def load_table(
    table_name: str,
    records: Any,
    db_session,
    run_context: dict[str, Any] | None = None,
    dry_run: bool = False,
) -> LoadResult:
    """Validate and load one extraction-owned table."""

    context = run_context or {}
    config = context.get("config")
    if config is None:
        config = ExtractionConfig()

    unexpected_columns = context.get(
        "unexpected_columns",
        config.validation_unexpected_columns,
    )
    rejected_format = context.get(
        "rejected_records_format",
        config.rejected_records_format,
    )
    rejected_dir = context.get("rejected_records_dir", config.rejected_records_dir)

    spec = get_table_spec(table_name)
    attempted_count = len(normalize_records(records))
    validation_result = validate_records(
        table_name,
        records,
        unexpected_columns=unexpected_columns,
    )

    rejected_path = write_rejected_records(
        table_name,
        validation_result.rejected_records,
        rejected_dir,
        file_format=rejected_format,
        metadata=context.get("rejected_record_metadata"),
    )

    if dry_run:
        inserted = 0
        updated = 0
        LOGGER.info(
            "Dry-run load for %s: attempted=%s valid=%s rejected=%s",
            table_name,
            attempted_count,
            len(validation_result.valid_records),
            len(validation_result.rejected_records),
        )
    else:
        inserted, updated = load_records(
            spec,
            validation_result.valid_records,
            db_session,
        )
        db_session.commit()
        LOGGER.info(
            "Loaded %s: attempted=%s inserted=%s updated=%s rejected=%s",
            table_name,
            attempted_count,
            inserted,
            updated,
            len(validation_result.rejected_records),
        )

    return LoadResult(
        table_name=table_name,
        attempted_count=attempted_count,
        valid_count=len(validation_result.valid_records),
        inserted_count=inserted,
        updated_count=updated,
        rejected_count=len(validation_result.rejected_records),
        dry_run=dry_run,
        rejected_records_path=rejected_path,
    )
