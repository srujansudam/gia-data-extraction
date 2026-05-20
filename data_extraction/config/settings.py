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
    db_encryption_enabled: bool = False
    db_key_secret_ref: str = "GIA_DB_KEY"
    db_logging_enabled: bool = True
    log_level: str = "INFO"
    log_file: str | None = None
    rejected_records_dir: str = "rejected_records"
    run_summary_dir: str = "logs/run_summaries"
    rejected_records_format: str = "jsonl"
    validation_unexpected_columns: str = "ignore"
    credential_provider: str = "environment"
    credential_provider_type: str = "env"
    passwordsafe_command: str | None = None
    passwordsafe_reference_argument_template: str = "{secret_ref}"
    passwordsafe_timeout_seconds: int = 30
    hris_api_token_ref: str = "GIA_HRIS_API_TOKEN"
    hris: dict[str, Any] | None = None
    database: dict[str, Any] | None = None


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

    _reject_plain_secret_values(values)
    _flatten_nested_sections(values)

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


def _reject_plain_secret_values(values: Mapping[str, Any]) -> None:
    forbidden = {"db_key", "db_encryption_key", "key", "password", "api_token"}
    present = _find_forbidden_secret_keys(values, forbidden)
    if present:
        raise ValueError(
            "Config must store secret references only, not secret values: "
            + ", ".join(sorted(present))
        )


def _find_forbidden_secret_keys(
    values: Mapping[str, Any],
    forbidden: set[str],
    prefix: str = "",
) -> set[str]:
    present: set[str] = set()
    for key, value in values.items():
        dotted_key = f"{prefix}.{key}" if prefix else key
        if key in forbidden:
            present.add(dotted_key)
        if isinstance(value, Mapping):
            present.update(_find_forbidden_secret_keys(value, forbidden, dotted_key))
    return present


def _flatten_nested_sections(values: dict[str, Any]) -> None:
    credentials = values.get("credentials")
    if isinstance(credentials, dict):
        if "provider_type" in credentials:
            values.setdefault("credential_provider_type", credentials["provider_type"])
        if "command" in credentials:
            values.setdefault("passwordsafe_command", credentials["command"])
        if "timeout_seconds" in credentials:
            values.setdefault("passwordsafe_timeout_seconds", credentials["timeout_seconds"])
        if "reference_argument_template" in credentials:
            values.setdefault(
                "passwordsafe_reference_argument_template",
                credentials["reference_argument_template"],
            )
        values.pop("credentials")

    hris = values.get("hris")
    if isinstance(hris, dict) and "api_token_ref" in hris:
        values.setdefault("hris_api_token_ref", hris["api_token_ref"])

    database = values.get("database")
    if isinstance(database, dict):
        if "path" in database:
            values.setdefault("db_path", database["path"])
        if "sqlcipher_enabled" in database:
            values.setdefault("db_encryption_enabled", database["sqlcipher_enabled"])
        if "key_secret_ref" in database:
            values.setdefault("db_key_secret_ref", database["key_secret_ref"])
