"""Connector abstractions."""

from data_extraction.connectors.file_connector import ManualFileConnector
from data_extraction.connectors.mock_connector import MockSourceConnector
from data_extraction.connectors.oracle_connector import OracleConnector, OracleQueryResult

__all__ = [
    "ManualFileConnector",
    "MockSourceConnector",
    "OracleConnector",
    "OracleQueryResult",
]
