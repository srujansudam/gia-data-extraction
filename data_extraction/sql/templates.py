"""SQL template loading helpers."""

from __future__ import annotations

from pathlib import Path


def load_sql_template(template_path: str | Path) -> str:
    path = Path(template_path)
    if not path.exists():
        raise FileNotFoundError(f"SQL template not found: {path}")
    return path.read_text(encoding="utf-8")


def bind_sql_template(
    sql: str,
    parameters: dict[str, object],
) -> tuple[str, dict[str, object]]:
    """Return SQL and bind parameters without string substitution."""

    return sql, dict(parameters)

