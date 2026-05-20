"""JSON config loading for Oracle source definitions."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class OracleConnectionConfig:
    alias: str
    dsn: str
    username_secret: str
    password_secret: str
    thin_mode: bool = True
    oracle_client_lib_dir: str | None = None
    oracle_client_config_dir: str | None = None


@dataclass(frozen=True)
class OracleSourceConfig:
    source_name: str
    source_type: str
    connection_alias: str
    credential_reference: str
    enabled: bool = True
    query_timeout: int | None = None
    fetch_size: int | None = None


@dataclass(frozen=True)
class OracleSourcesConfig:
    connections: dict[str, OracleConnectionConfig]
    sources: tuple[OracleSourceConfig, ...]


def load_oracle_sources_config(config_path: str | Path) -> OracleSourcesConfig:
    path = Path(config_path)
    with path.open("r", encoding="utf-8-sig") as config_file:
        raw_config = json.load(config_file)

    if not isinstance(raw_config, dict):
        raise ValueError("Oracle sources config must contain a JSON object.")

    raw_connections = raw_config.get("connections", {})
    if not isinstance(raw_connections, dict):
        raise ValueError("'connections' must be a JSON object keyed by alias.")

    connections = {
        alias: OracleConnectionConfig(
            alias=alias,
            dsn=str(raw_connection["dsn"]),
            username_secret=str(raw_connection["username_secret"]),
            password_secret=str(raw_connection["password_secret"]),
            thin_mode=bool(raw_connection.get("thin_mode", True)),
            oracle_client_lib_dir=raw_connection.get("oracle_client_lib_dir"),
            oracle_client_config_dir=raw_connection.get("oracle_client_config_dir"),
        )
        for alias, raw_connection in raw_connections.items()
    }

    raw_sources = raw_config.get("sources", [])
    if not isinstance(raw_sources, list):
        raise ValueError("'sources' must be a list.")

    sources = tuple(_parse_source(raw_source) for raw_source in raw_sources)
    for source in sources:
        if source.enabled and source.connection_alias not in connections:
            raise ValueError(
                f"Enabled Oracle source references unknown connection alias: "
                f"{source.connection_alias}"
            )

    return OracleSourcesConfig(connections=connections, sources=sources)


def _parse_source(raw_source: Any) -> OracleSourceConfig:
    if not isinstance(raw_source, dict):
        raise ValueError("Each Oracle source must be a JSON object.")

    required = ("source_name", "source_type", "connection_alias", "credential_reference")
    missing = [key for key in required if key not in raw_source]
    if missing:
        raise ValueError(f"Oracle source missing required field(s): {', '.join(missing)}")

    source_type = str(raw_source["source_type"])
    if source_type != "oracle":
        raise ValueError(f"Unsupported source_type for Oracle config: {source_type}")

    return OracleSourceConfig(
        source_name=str(raw_source["source_name"]),
        source_type=source_type,
        connection_alias=str(raw_source["connection_alias"]),
        credential_reference=str(raw_source["credential_reference"]),
        enabled=bool(raw_source.get("enabled", True)),
        query_timeout=raw_source.get("query_timeout"),
        fetch_size=raw_source.get("fetch_size"),
    )
