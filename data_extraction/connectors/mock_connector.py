"""Mock source connector for orchestration tests and dry runs."""

from __future__ import annotations

from typing import Any, Sequence

from data_extraction.connectors.oracle_connector import OracleQueryResult


class MockSourceConnector:
    def __init__(self, records: Sequence[dict[str, Any]] | None = None) -> None:
        self.records = list(records or [])
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def execute_query(
        self,
        sql: str,
        parameters: dict[str, Any] | None = None,
        *,
        as_dataframe: bool = False,
    ):
        self.calls.append((sql, dict(parameters or {})))
        result = OracleQueryResult(records=list(self.records))
        return result.to_dataframe() if as_dataframe else result

