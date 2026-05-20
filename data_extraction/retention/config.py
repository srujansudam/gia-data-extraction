"""Retention policy configuration."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TableRetentionRule:
    table_name: str
    date_column: str
    enabled: bool = True
    app_side: bool = False
    allow_master_table_purge: bool = False


@dataclass(frozen=True)
class FileRetentionRule:
    path: str
    glob: str = "*"
    enabled: bool = False


@dataclass(frozen=True)
class RetentionPolicyConfig:
    enabled: bool = False
    retention_days: int = 730
    run_after_successful_extraction: bool = False
    vacuum_after_purge: bool = False
    table_rules: tuple[TableRetentionRule, ...] = ()
    file_rules: tuple[FileRetentionRule, ...] = ()


def load_retention_policy_config(path: str | Path) -> RetentionPolicyConfig:
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Retention config file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as config_file:
        payload = json.load(config_file)
    if not isinstance(payload, dict):
        raise ValueError("Retention config must contain a JSON object.")

    table_rules = tuple(
        TableRetentionRule(
            table_name=_required_string(item, "table_name"),
            date_column=_required_string(item, "date_column"),
            enabled=bool(item.get("enabled", True)),
            app_side=bool(item.get("app_side", False)),
            allow_master_table_purge=bool(item.get("allow_master_table_purge", False)),
        )
        for item in payload.get("table_rules", ())
    )
    file_rules = tuple(
        FileRetentionRule(
            path=_required_string(item, "path"),
            glob=str(item.get("glob", "*")),
            enabled=bool(item.get("enabled", False)),
        )
        for item in payload.get("file_rules", ())
    )

    retention_days = int(payload.get("retention_days", 730))
    if retention_days <= 0:
        raise ValueError("retention_days must be greater than zero.")

    return RetentionPolicyConfig(
        enabled=bool(payload.get("enabled", False)),
        retention_days=retention_days,
        run_after_successful_extraction=bool(
            payload.get("run_after_successful_extraction", False)
        ),
        vacuum_after_purge=bool(payload.get("vacuum_after_purge", False)),
        table_rules=table_rules,
        file_rules=file_rules,
    )


def _required_string(item: Any, key: str) -> str:
    if not isinstance(item, dict):
        raise ValueError("Retention rules must be JSON objects.")
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Retention rule requires non-empty string field: {key}")
    return value.strip()
