"""Admin log export from existing target_schema logs table."""

from __future__ import annotations

import csv
from datetime import date, datetime, time, timedelta
import json
from pathlib import Path
from typing import Literal

from data_extraction.config.settings import ExtractionConfig
from data_extraction.credentials import CredentialProvider
from data_extraction.loaders import connect_to_target_db_from_config


LogExportFormat = Literal["csv", "jsonl"]


def export_logs(
    config: ExtractionConfig,
    credential_provider: CredentialProvider,
    *,
    from_date: str | date,
    to_date: str | date,
    output_path: str | Path,
    output_format: LogExportFormat | None = None,
) -> Path:
    start_date = _parse_date(from_date)
    end_date = _parse_date(to_date)
    start_dt = datetime.combine(start_date, time.min)
    end_dt = datetime.combine(end_date + timedelta(days=1), time.min)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    fmt = output_format or ("jsonl" if output.suffix.lower() == ".jsonl" else "csv")

    connection = connect_to_target_db_from_config(config, credential_provider)
    try:
        rows = connection.execute(
            """
            SELECT date_time, level, message, username
            FROM logs
            WHERE date_time >= ? AND date_time < ?
            ORDER BY date_time
            """,
            (start_dt.isoformat(sep=" "), end_dt.isoformat(sep=" ")),
        ).fetchall()
    finally:
        connection.close()

    if fmt == "jsonl":
        with output.open("w", encoding="utf-8") as output_file:
            for row in rows:
                output_file.write(
                    json.dumps(
                        {
                            "date_time": row[0],
                            "level": row[1],
                            "message": row[2],
                            "username": row[3],
                        },
                        default=str,
                    )
                    + "\n"
                )
    elif fmt == "csv":
        with output.open("w", encoding="utf-8", newline="") as output_file:
            writer = csv.writer(output_file)
            writer.writerow(["date_time", "level", "message", "username"])
            writer.writerows(rows)
    else:
        raise ValueError(f"Unsupported log export format: {fmt}")

    return output


def _parse_date(value: str | date) -> date:
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)

