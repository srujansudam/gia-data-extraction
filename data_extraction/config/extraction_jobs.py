"""JSON config loading for orchestrated extraction jobs."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ExtractionJobConfig:
    job_name: str
    enabled: bool
    source_name: str
    source_type: str
    source_group: str
    target_table: str
    sql_template_path: str | None = None
    manual_source_name: str | None = None
    parameters: dict[str, Any] | None = None
    date_parameter_mapping: dict[str, str] | None = None
    depends_on: tuple[str, ...] = ()
    chunking: dict[str, Any] | None = None
    allow_backfill: bool = True
    allow_daily: bool = True
    mock_records: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class ExtractionJobsConfig:
    jobs: tuple[ExtractionJobConfig, ...]


def load_extraction_jobs_config(config_path: str | Path) -> ExtractionJobsConfig:
    path = Path(config_path)
    with path.open("r", encoding="utf-8-sig") as config_file:
        raw_config = json.load(config_file)

    if not isinstance(raw_config, dict):
        raise ValueError("Extraction jobs config must contain a JSON object.")

    raw_jobs = raw_config.get("jobs")
    if not isinstance(raw_jobs, list):
        raise ValueError("Extraction jobs config must contain a 'jobs' list.")

    base_dir = path.parent
    return ExtractionJobsConfig(
        jobs=tuple(_parse_job(raw_job, base_dir) for raw_job in raw_jobs)
    )


def _parse_job(raw_job: Any, base_dir: Path) -> ExtractionJobConfig:
    if not isinstance(raw_job, dict):
        raise ValueError("Each extraction job must be a JSON object.")

    required = ("job_name", "source_name", "source_type", "source_group", "target_table")
    missing = [key for key in required if key not in raw_job]
    if missing:
        raise ValueError(f"Extraction job missing required field(s): {', '.join(missing)}")

    sql_template_path = raw_job.get("sql_template_path")
    if sql_template_path:
        path = Path(sql_template_path)
        if not path.is_absolute():
            path = base_dir.parent / path
        sql_template_path = str(path)

    return ExtractionJobConfig(
        job_name=str(raw_job["job_name"]),
        enabled=bool(raw_job.get("enabled", True)),
        source_name=str(raw_job["source_name"]),
        source_type=str(raw_job["source_type"]),
        source_group=str(raw_job["source_group"]),
        target_table=str(raw_job["target_table"]),
        sql_template_path=sql_template_path,
        manual_source_name=raw_job.get("manual_source_name"),
        parameters=dict(raw_job.get("parameters", {})),
        date_parameter_mapping=dict(raw_job.get("date_parameter_mapping", {})),
        depends_on=tuple(raw_job.get("depends_on", ())),
        chunking=raw_job.get("chunking"),
        allow_backfill=bool(raw_job.get("allow_backfill", True)),
        allow_daily=bool(raw_job.get("allow_daily", True)),
        mock_records=tuple(dict(record) for record in raw_job.get("mock_records", ())),
    )

