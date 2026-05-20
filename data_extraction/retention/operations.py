"""Apply configured local retention rules."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta
import json
import logging
from pathlib import Path
import sqlite3
from typing import Any

from data_extraction.config.settings import ExtractionConfig
from data_extraction.credentials import CredentialProvider
from data_extraction.loaders import connect_to_target_db_from_config
from data_extraction.retention.config import (
    FileRetentionRule,
    RetentionPolicyConfig,
    TableRetentionRule,
)


RETENTION_ELIGIBLE_TABLES: dict[str, str] = {
    "transaction_data": "transaction_date_time",
    "dormant_account": "date",
    "credit_cards": "date",
    "exchange_rate": "transaction_date",
    "enquiry": "start_time",
    "eom_book_balance": "eom_date",
    "logs": "date_time",
    "trigger_change_log": "timestamp",
}

MASTER_REFERENCE_TABLES = {
    "customer_data",
    "account_data",
    "users",
    "loans",
    "office_accounts",
    "allowed_third_party",
    "third_party_access",
    "related_parties",
    "legal_rulings",
}

PROTECTED_FILE_DIR_NAMES = {"config", "docs", "data_extraction", "deployment", "packaging", "data"}


@dataclass(frozen=True)
class TableRetentionResult:
    table_name: str
    date_column: str
    rows_matched: int = 0
    rows_deleted: int = 0
    dry_run: bool = False
    skipped: bool = False
    error: str | None = None


@dataclass(frozen=True)
class FileRetentionResult:
    path: str
    glob: str
    files_matched: int = 0
    files_deleted: int = 0
    dry_run: bool = False
    skipped: bool = False
    error: str | None = None


@dataclass(frozen=True)
class RetentionResult:
    enabled: bool
    dry_run: bool
    as_of_date: str
    cutoff_date: str
    retention_days: int
    tables_evaluated: tuple[TableRetentionResult, ...]
    files_evaluated: tuple[FileRetentionResult, ...]
    vacuum_performed: bool = False
    errors: tuple[str, ...] = ()
    skipped_reason: str | None = None

    @property
    def rows_deleted(self) -> int:
        return sum(result.rows_deleted for result in self.tables_evaluated)

    @property
    def rows_would_delete(self) -> int:
        return sum(result.rows_matched for result in self.tables_evaluated)

    @property
    def files_deleted(self) -> int:
        return sum(result.files_deleted for result in self.files_evaluated)

    @property
    def files_would_delete(self) -> int:
        return sum(result.files_matched for result in self.files_evaluated)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["rows_deleted"] = self.rows_deleted
        payload["rows_would_delete"] = self.rows_would_delete
        payload["files_deleted"] = self.files_deleted
        payload["files_would_delete"] = self.files_would_delete
        return payload


def calculate_cutoff_date(as_of_date: date, retention_days: int = 730) -> date:
    return as_of_date - timedelta(days=retention_days)


def apply_retention_policy(
    policy: RetentionPolicyConfig,
    config: ExtractionConfig,
    credential_provider: CredentialProvider,
    *,
    as_of_date: date,
    dry_run: bool = False,
    logger: logging.Logger | None = None,
) -> RetentionResult:
    cutoff_date = calculate_cutoff_date(as_of_date, policy.retention_days)
    if not policy.enabled:
        return RetentionResult(
            enabled=False,
            dry_run=dry_run,
            as_of_date=as_of_date.isoformat(),
            cutoff_date=cutoff_date.isoformat(),
            retention_days=policy.retention_days,
            tables_evaluated=(),
            files_evaluated=(),
            skipped_reason="retention policy disabled",
        )

    log = logger or logging.getLogger(__name__)
    connection = connect_to_target_db_from_config(config, credential_provider)
    table_results: list[TableRetentionResult] = []
    file_results: list[FileRetentionResult] = []
    errors: list[str] = []
    vacuum_performed = False

    try:
        for rule in policy.table_rules:
            result = _apply_table_rule(connection, rule, cutoff_date, dry_run=dry_run)
            table_results.append(result)
            if result.error:
                errors.append(result.error)
            log.info(
                "Retention table %s matched=%s deleted=%s dry_run=%s skipped=%s",
                result.table_name,
                result.rows_matched,
                result.rows_deleted,
                result.dry_run,
                result.skipped,
            )

        for rule in policy.file_rules:
            result = _apply_file_rule(rule, cutoff_date, dry_run=dry_run)
            file_results.append(result)
            if result.error:
                errors.append(result.error)
            log.info(
                "Retention files %s matched=%s deleted=%s dry_run=%s skipped=%s",
                result.path,
                result.files_matched,
                result.files_deleted,
                result.dry_run,
                result.skipped,
            )

        if not dry_run:
            connection.commit()
            if policy.vacuum_after_purge:
                connection.execute("VACUUM")
                vacuum_performed = True
    except Exception as exc:
        connection.rollback()
        errors.append(str(exc))
    finally:
        _write_db_log_safely(connection, as_of_date, table_results, file_results, errors, dry_run)
        connection.close()

    return RetentionResult(
        enabled=True,
        dry_run=dry_run,
        as_of_date=as_of_date.isoformat(),
        cutoff_date=cutoff_date.isoformat(),
        retention_days=policy.retention_days,
        tables_evaluated=tuple(table_results),
        files_evaluated=tuple(file_results),
        vacuum_performed=vacuum_performed,
        errors=tuple(errors),
    )


def _apply_table_rule(
    connection: sqlite3.Connection,
    rule: TableRetentionRule,
    cutoff_date: date,
    *,
    dry_run: bool,
) -> TableRetentionResult:
    if not rule.enabled:
        return TableRetentionResult(
            table_name=rule.table_name,
            date_column=rule.date_column,
            dry_run=dry_run,
            skipped=True,
        )

    validation_error = _validate_table_rule(rule)
    if validation_error:
        return TableRetentionResult(
            table_name=rule.table_name,
            date_column=rule.date_column,
            dry_run=dry_run,
            skipped=True,
            error=validation_error,
        )

    cutoff_value = datetime.combine(cutoff_date, time.min).isoformat(sep=" ")
    table_name = _quote_identifier(rule.table_name)
    date_column = _quote_identifier(rule.date_column)
    try:
        matched = connection.execute(
            f"SELECT COUNT(*) FROM {table_name} WHERE {date_column} < ?",
            (cutoff_value,),
        ).fetchone()[0]
        deleted = 0
        if not dry_run and matched:
            cursor = connection.execute(
                f"DELETE FROM {table_name} WHERE {date_column} < ?",
                (cutoff_value,),
            )
            deleted = cursor.rowcount if cursor.rowcount is not None else matched
        return TableRetentionResult(
            table_name=rule.table_name,
            date_column=rule.date_column,
            rows_matched=matched,
            rows_deleted=deleted,
            dry_run=dry_run,
        )
    except sqlite3.Error as exc:
        return TableRetentionResult(
            table_name=rule.table_name,
            date_column=rule.date_column,
            dry_run=dry_run,
            skipped=True,
            error=str(exc),
        )


def _apply_file_rule(
    rule: FileRetentionRule,
    cutoff_date: date,
    *,
    dry_run: bool,
) -> FileRetentionResult:
    if not rule.enabled:
        return FileRetentionResult(
            path=rule.path,
            glob=rule.glob,
            dry_run=dry_run,
            skipped=True,
        )

    root = Path(rule.path)
    if _is_protected_path(root):
        return FileRetentionResult(
            path=rule.path,
            glob=rule.glob,
            dry_run=dry_run,
            skipped=True,
            error=f"Refusing to purge protected path: {rule.path}",
        )
    if not root.exists():
        return FileRetentionResult(
            path=rule.path,
            glob=rule.glob,
            dry_run=dry_run,
            skipped=True,
        )

    cutoff_dt = datetime.combine(cutoff_date, time.min)
    candidates = [
        path
        for path in root.glob(rule.glob)
        if path.is_file() and datetime.fromtimestamp(path.stat().st_mtime) < cutoff_dt
    ]
    deleted = 0
    if not dry_run:
        for path in candidates:
            path.unlink()
            deleted += 1
    return FileRetentionResult(
        path=rule.path,
        glob=rule.glob,
        files_matched=len(candidates),
        files_deleted=deleted,
        dry_run=dry_run,
    )


def _validate_table_rule(rule: TableRetentionRule) -> str | None:
    if rule.table_name in MASTER_REFERENCE_TABLES and not rule.allow_master_table_purge:
        return f"Refusing to purge master/reference table by default: {rule.table_name}"
    expected_column = RETENTION_ELIGIBLE_TABLES.get(rule.table_name)
    if expected_column is None:
        return f"Retention table is not explicitly allow-listed: {rule.table_name}"
    if expected_column != rule.date_column:
        return (
            f"Retention date column mismatch for {rule.table_name}: "
            f"expected {expected_column}, got {rule.date_column}"
        )
    return None


def _quote_identifier(value: str) -> str:
    if not value.replace("_", "").isalnum():
        raise ValueError(f"Unsafe SQL identifier in retention config: {value}")
    return f'"{value}"'


def _is_protected_path(path: Path) -> bool:
    parts = {part.lower() for part in path.parts}
    return bool(parts & PROTECTED_FILE_DIR_NAMES)


def _write_db_log_safely(
    connection: sqlite3.Connection,
    as_of_date: date,
    table_results: list[TableRetentionResult],
    file_results: list[FileRetentionResult],
    errors: list[str],
    dry_run: bool,
) -> None:
    try:
        payload = {
            "event_type": "RETENTION_APPLIED",
            "as_of_date": as_of_date.isoformat(),
            "dry_run": dry_run,
            "tables_evaluated": len(table_results),
            "files_evaluated": len(file_results),
            "errors": errors,
        }
        connection.execute(
            "INSERT INTO logs (date_time, level, message, username) VALUES (?, ?, ?, ?)",
            (
                datetime.now().isoformat(sep=" "),
                "INFO" if not errors else "ERROR",
                json.dumps(payload),
                "system",
            ),
        )
        connection.commit()
    except Exception:
        connection.rollback()
