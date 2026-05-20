"""Load result objects."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LoadResult:
    table_name: str
    attempted_count: int
    valid_count: int
    inserted_count: int
    updated_count: int
    rejected_count: int
    dry_run: bool
    rejected_records_path: Path | None = None

