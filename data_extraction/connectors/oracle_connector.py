"""Oracle connector abstraction for ORION and Flexcube sources."""

from __future__ import annotations

from dataclasses import dataclass
import importlib
import threading
from typing import Any, Sequence

import pandas as pd

from data_extraction.config.oracle_sources import OracleConnectionConfig
from data_extraction.credentials import CredentialProvider


_ORACLE_CLIENT_INIT_LOCK = threading.Lock()
_ORACLE_CLIENT_INITIALIZED = False


@dataclass(frozen=True)
class OracleQueryResult:
    records: list[dict[str, Any]]

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(self.records)


class OracleConnector:
    """Execute parameterized SQL against Oracle, or return mock records in dry-run mode."""

    def __init__(
        self,
        connection_config: OracleConnectionConfig,
        credential_provider: CredentialProvider,
        *,
        dry_run: bool = False,
        mock_records: Sequence[dict[str, Any]] | None = None,
    ) -> None:
        self.connection_config = connection_config
        self.credential_provider = credential_provider
        self.dry_run = dry_run
        self.mock_records = list(mock_records or [])

    def execute_query(
        self,
        sql: str,
        parameters: dict[str, Any] | None = None,
        *,
        as_dataframe: bool = False,
        fetch_size: int | None = None,
        query_timeout: int | None = None,
    ) -> OracleQueryResult | pd.DataFrame:
        if self.dry_run:
            result = OracleQueryResult(records=list(self.mock_records))
            return result.to_dataframe() if as_dataframe else result

        oracledb = importlib.import_module("oracledb")
        self._initialize_thick_mode_if_configured(oracledb)
        username = self.credential_provider.get_secret(
            self.connection_config.username_secret
        )
        password = self.credential_provider.get_secret(
            self.connection_config.password_secret
        )

        with oracledb.connect(
            user=username,
            password=password,
            dsn=self.connection_config.dsn,
        ) as connection:
            with connection.cursor() as cursor:
                if fetch_size:
                    cursor.arraysize = fetch_size
                if query_timeout:
                    cursor.call_timeout = query_timeout * 1000
                cursor.execute(sql, parameters or {})
                columns = [column[0].lower() for column in cursor.description or ()]
                records = [dict(zip(columns, row, strict=True)) for row in cursor]

        result = OracleQueryResult(records=records)
        return result.to_dataframe() if as_dataframe else result

    def _initialize_thick_mode_if_configured(self, oracledb: Any) -> None:
        if self.connection_config.thin_mode:
            return

        global _ORACLE_CLIENT_INITIALIZED
        with _ORACLE_CLIENT_INIT_LOCK:
            if _ORACLE_CLIENT_INITIALIZED:
                return

            kwargs: dict[str, str] = {}
            if self.connection_config.oracle_client_lib_dir:
                kwargs["lib_dir"] = self.connection_config.oracle_client_lib_dir
            if self.connection_config.oracle_client_config_dir:
                kwargs["config_dir"] = self.connection_config.oracle_client_config_dir

            oracledb.init_oracle_client(**kwargs)
            _ORACLE_CLIENT_INITIALIZED = True


def reset_oracle_client_initialization_for_tests() -> None:
    global _ORACLE_CLIENT_INITIALIZED
    with _ORACLE_CLIENT_INIT_LOCK:
        _ORACLE_CLIENT_INITIALIZED = False
