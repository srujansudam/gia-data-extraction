"""Target SQLite/SQLCipher connection factory."""

from __future__ import annotations

import importlib
import sqlite3
from pathlib import Path
from types import ModuleType
from typing import Any

from data_extraction.config.settings import ExtractionConfig
from data_extraction.credentials import CredentialProvider


def connect_to_target_db(
    db_path: str | Path,
    encryption_key: str | None = None,
    *,
    timeout: float = 30.0,
) -> Any:
    """Open a target database connection.

    When ``encryption_key`` is provided, pysqlcipher3 is required and the key is
    applied with ``PRAGMA key``. Without a key, this falls back to the standard
    library sqlite3 connection for local development and tests.
    """

    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if encryption_key:
        driver = _import_sqlcipher_driver()
        connection = driver.connect(str(path), timeout=timeout)
        escaped_key = encryption_key.replace("'", "''")
        connection.execute(f"PRAGMA key = '{escaped_key}'")
        return connection

    return sqlite3.connect(str(path), timeout=timeout)


def _import_sqlcipher_driver() -> ModuleType:
    try:
        return importlib.import_module("pysqlcipher3.dbapi2")
    except ImportError as exc:
        raise RuntimeError(
            "SQLCipher encryption requested but pysqlcipher3 is not installed."
        ) from exc


def get_db_encryption_key(
    config: ExtractionConfig,
    credential_provider: CredentialProvider,
) -> str | None:
    """Retrieve the SQLCipher key by reference when encryption is enabled."""

    if not config.db_encryption_enabled:
        return None
    return credential_provider.get_secret(config.db_key_secret_ref)


def connect_to_target_db_from_config(
    config: ExtractionConfig,
    credential_provider: CredentialProvider,
    *,
    timeout: float = 30.0,
) -> Any:
    encryption_key = get_db_encryption_key(config, credential_provider)
    return connect_to_target_db(config.db_path, encryption_key, timeout=timeout)
