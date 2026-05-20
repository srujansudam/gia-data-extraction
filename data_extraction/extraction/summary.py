"""Run summary models and writer."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
import json
from pathlib import Path
from typing import Any

from data_extraction.extraction.run_context import RunContext


@dataclass(frozen=True)
class JobRunSummary:
    job_name: str
    target_table: str
    source_group: str
    status: str
    rows_attempted: int = 0
    rows_inserted: int = 0
    rows_updated: int = 0
    rows_rejected: int = 0
    error: str | None = None


@dataclass(frozen=True)
class RunSummary:
    run_id: str
    mode: str
    started_at: str
    ended_at: str
    credential_provider_type: str
    db_encryption_configured: bool
    log_file_path: str | None
    db_logging_enabled: bool
    rejected_records_dir: str
    run_summary_dir: str
    jobs_planned: int
    jobs_succeeded: int
    jobs_failed: int
    rows_attempted: int
    rows_inserted: int
    rows_updated: int
    rows_rejected: int
    skipped_jobs: tuple[str, ...]
    dry_run: bool
    job_summaries: tuple[JobRunSummary, ...]
    retention_result: dict[str, Any] | None = None


def build_run_summary(
    context: RunContext,
    job_summaries: list[JobRunSummary],
    skipped_jobs: tuple[str, ...],
    *,
    jobs_planned: int | None = None,
    ended_at: datetime | None = None,
    retention_result: dict[str, Any] | None = None,
) -> RunSummary:
    ended = ended_at or datetime.now()
    succeeded = sum(1 for summary in job_summaries if summary.status == "succeeded")
    failed = sum(1 for summary in job_summaries if summary.status == "failed")
    return RunSummary(
        run_id=context.run_id,
        mode=context.mode,
        started_at=context.started_at.isoformat(),
        ended_at=ended.isoformat(),
        credential_provider_type=context.credential_provider_type,
        db_encryption_configured=context.db_encryption_configured,
        log_file_path=context.log_file_path,
        db_logging_enabled=context.db_logging_enabled,
        rejected_records_dir=context.rejected_records_dir,
        run_summary_dir=context.run_summary_dir,
        jobs_planned=jobs_planned if jobs_planned is not None else len(job_summaries),
        jobs_succeeded=succeeded,
        jobs_failed=failed,
        rows_attempted=sum(summary.rows_attempted for summary in job_summaries),
        rows_inserted=sum(summary.rows_inserted for summary in job_summaries),
        rows_updated=sum(summary.rows_updated for summary in job_summaries),
        rows_rejected=sum(summary.rows_rejected for summary in job_summaries),
        skipped_jobs=skipped_jobs,
        dry_run=context.dry_run,
        job_summaries=tuple(job_summaries),
        retention_result=retention_result,
    )


def write_run_summary(summary: RunSummary, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_to_jsonable(summary), indent=2), encoding="utf-8")
    return path


def _to_jsonable(value: Any) -> Any:
    if hasattr(value, "__dataclass_fields__"):
        return {key: _to_jsonable(item) for key, item in asdict(value).items()}
    if isinstance(value, tuple):
        return [_to_jsonable(item) for item in value]
    return value
