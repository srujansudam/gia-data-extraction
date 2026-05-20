"""Configuration loading for extraction runs.

Configuration may come from an optional JSON file and environment variables.
Secrets are referenced by environment-variable names, not stored as values.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
import json
import os
from pathlib import Path
from typing import Any, Mapping


ENV_PREFIX = "GIA_"


@dataclass(frozen=True)
class ExtractionConfig:
    db_path: str = "audit.db"
    db_key_env_var: str = "GIA_DB_KEY"
    log_level: str = "INFO"
    log_file: str | None = None
    rejected_records_dir: str = "rejected_records"
    run_summary_dir: str = "logs/run_summaries"
    rejected_records_format: str = "jsonl"
    validation_unexpected_columns: str = "ignore"
    credential_provider: str = "environment"


def load_config(
    config_path: str | Path | None = None,
    environ: Mapping[str, str] | None = None,
) -> ExtractionConfig:
    """Load extraction configuration from JSON and environment variables."""

    env = environ or os.environ
    values: dict[str, Any] = {}

    if config_path:
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")
        with path.open("r", encoding="utf-8") as config_file:
            loaded = json.load(config_file)
        if not isinstance(loaded, dict):
            raise ValueError("Config file must contain a JSON object.")
        values.update(loaded)

    valid_fields = {field.name for field in fields(ExtractionConfig)}
    unknown_fields = set(values) - valid_fields
    if unknown_fields:
        unknown = ", ".join(sorted(unknown_fields))
        raise ValueError(f"Unknown config field(s): {unknown}")

    for field in fields(ExtractionConfig):
        env_name = f"{ENV_PREFIX}{field.name.upper()}"
        if env_name in env:
            values[field.name] = env[env_name]

    return ExtractionConfig(**values)
