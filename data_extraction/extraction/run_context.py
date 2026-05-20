"""Run context for one extraction batch."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from uuid import uuid4


@dataclass(frozen=True)
class RunContext:
    mode: str
    dry_run: bool
    run_id: str = field(default_factory=lambda: uuid4().hex)
    run_date: date | None = None
    from_date: date | None = None
    to_date: date | None = None
    selected_tables: tuple[str, ...] = ()
    selected_sources: tuple[str, ...] = ()
    config_paths: tuple[str, ...] = ()
    started_at: datetime = field(default_factory=datetime.now)
    rejected_records_dir: str = "rejected_records"
    run_summary_dir: str = "logs/run_summaries"
    target_db_path: str = "audit.db"
    credential_provider_type: str = "env"
    db_encryption_configured: bool = False
    log_file_path: str | None = None
    db_logging_enabled: bool = True
    fail_fast: bool = True

    @property
    def summary_path(self) -> Path:
        return Path(self.run_summary_dir) / f"{self.run_id}.json"
