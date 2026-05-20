"""JSON config loading for manual file sources."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ManualFileSource:
    source_name: str
    target_table: str | None
    file_path: str
    sheet_name: str | int | None = None
    header_row: int = 0
    column_mappings: dict[str, str] | None = None
    default_values: dict[str, Any] | None = None
    date_format_hints: dict[str, str] | None = None
    load_enabled: bool = True
    unexpected_columns: str = "ignore"


@dataclass(frozen=True)
class ManualSourcesConfig:
    sources: tuple[ManualFileSource, ...]
    rejected_records_dir: str | None = None
    rejected_records_format: str | None = None


def load_manual_sources_config(config_path: str | Path) -> ManualSourcesConfig:
    path = Path(config_path)
    with path.open("r", encoding="utf-8-sig") as config_file:
        raw_config = json.load(config_file)

    if not isinstance(raw_config, dict):
        raise ValueError("Manual sources config must contain a JSON object.")

    raw_sources = raw_config.get("sources")
    if not isinstance(raw_sources, list):
        raise ValueError("Manual sources config must contain a 'sources' list.")

    base_dir = path.parent
    sources = tuple(_parse_source(raw_source, base_dir) for raw_source in raw_sources)
    return ManualSourcesConfig(
        sources=sources,
        rejected_records_dir=raw_config.get("rejected_records_dir"),
        rejected_records_format=raw_config.get("rejected_records_format"),
    )


def _parse_source(raw_source: Any, base_dir: Path) -> ManualFileSource:
    if not isinstance(raw_source, dict):
        raise ValueError("Each manual source must be a JSON object.")

    required = ("source_name", "file_path")
    missing = [key for key in required if key not in raw_source]
    if missing:
        raise ValueError(f"Manual source is missing required field(s): {', '.join(missing)}")

    load_enabled = bool(raw_source.get("load_enabled", True))
    target_table = raw_source.get("target_table")
    if load_enabled and not target_table:
        raise ValueError("Enabled manual source must define target_table.")

    file_path = Path(raw_source["file_path"])
    if not file_path.is_absolute():
        file_path = base_dir / file_path

    return ManualFileSource(
        source_name=str(raw_source["source_name"]),
        target_table=str(target_table) if target_table else None,
        file_path=str(file_path),
        sheet_name=raw_source.get("sheet_name"),
        header_row=int(raw_source.get("header_row", 0)),
        column_mappings=dict(raw_source.get("column_mappings", {})),
        default_values=dict(raw_source.get("default_values", {})),
        date_format_hints=dict(raw_source.get("date_format_hints", {})),
        load_enabled=load_enabled,
        unexpected_columns=str(raw_source.get("unexpected_columns", "ignore")),
    )
