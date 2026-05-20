"""Manual Excel/CSV ingestion orchestration."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from data_extraction.config.manual_sources import load_manual_sources_config
from data_extraction.config.settings import ExtractionConfig
from data_extraction.connectors import ManualFileConnector
from data_extraction.loaders import load_table
from data_extraction.loaders.result import LoadResult
from data_extraction.models import target_schema
from data_extraction.transforms import ExcelToTableTransformer


LOGGER = logging.getLogger(__name__)


def run_manual_file_ingestion(
    config_path: str | Path,
    extraction_config: ExtractionConfig,
    *,
    dry_run: bool = False,
    db_session=None,
    selected_source_names: tuple[str, ...] = (),
) -> list[LoadResult]:
    manual_config = load_manual_sources_config(config_path)
    owns_session = db_session is None and not dry_run
    session = db_session
    engine = None

    if owns_session:
        engine = create_engine(f"sqlite:///{extraction_config.db_path}")
        target_schema.Base.metadata.create_all(engine)
        session = sessionmaker(bind=engine)()

    connector = ManualFileConnector()
    transformer = ExcelToTableTransformer()
    results: list[LoadResult] = []

    try:
        for source in manual_config.sources:
            if selected_source_names and source.source_name not in selected_source_names:
                continue
            if not source.load_enabled:
                LOGGER.info("Skipping disabled manual source: %s", source.source_name)
                continue
            if not source.target_table:
                raise ValueError(f"Enabled manual source has no target table: {source.source_name}")

            frame = connector.read(
                source.file_path,
                sheet_name=source.sheet_name,
                header_row=source.header_row,
            )
            records = transformer.transform(frame, source)
            run_context: dict[str, Any] = {
                "config": extraction_config,
                "unexpected_columns": source.unexpected_columns,
                "rejected_record_metadata": {
                    "source_name": source.source_name,
                    "source_file": str(source.file_path),
                    "target_table": source.target_table,
                },
            }
            if manual_config.rejected_records_dir:
                run_context["rejected_records_dir"] = manual_config.rejected_records_dir
            if manual_config.rejected_records_format:
                run_context["rejected_records_format"] = manual_config.rejected_records_format

            results.append(
                load_table(
                    source.target_table,
                    records,
                    session,
                    run_context=run_context,
                    dry_run=dry_run,
                )
            )
    finally:
        if owns_session and session is not None:
            session.close()
        if engine is not None:
            engine.dispose()

    return results
