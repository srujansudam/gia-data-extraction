"""Rejected-record persistence helpers."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Literal

from data_extraction.validation.result import RejectedRecord


RejectedRecordFormat = Literal["jsonl", "csv"]


def write_rejected_records(
    table_name: str,
    rejected_records: list[RejectedRecord],
    output_dir: str | Path,
    *,
    file_format: RejectedRecordFormat = "jsonl",
    metadata: dict[str, Any] | None = None,
) -> Path | None:
    if not rejected_records:
        return None

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{table_name}_rejected.{file_format}"
    output_metadata = {
        "target_table": table_name,
        **(metadata or {}),
    }

    if file_format == "jsonl":
        _write_jsonl(path, rejected_records, output_metadata)
    elif file_format == "csv":
        _write_csv(path, rejected_records, output_metadata)
    else:
        raise ValueError(f"Unsupported rejected-record format: {file_format}")

    return path


def _write_jsonl(
    path: Path,
    rejected_records: list[RejectedRecord],
    metadata: dict[str, Any],
) -> None:
    with path.open("w", encoding="utf-8") as output_file:
        for rejected in rejected_records:
            payload = {
                **metadata,
                "row_index": rejected.row_index,
                "record": rejected.record,
                "errors": [
                    {
                        "column": error.column,
                        "code": error.code,
                        "message": error.message,
                    }
                    for error in rejected.errors
                ],
            }
            output_file.write(json.dumps(payload, default=str) + "\n")


def _write_csv(
    path: Path,
    rejected_records: list[RejectedRecord],
    metadata: dict[str, Any],
) -> None:
    fieldnames = [*metadata.keys(), "row_index", "record", "errors"]
    with path.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fieldnames)
        writer.writeheader()
        for rejected in rejected_records:
            writer.writerow(
                {
                    **metadata,
                    "row_index": rejected.row_index,
                    "record": json.dumps(rejected.record, default=str),
                    "errors": json.dumps(
                        [
                            {
                                "column": error.column,
                                "code": error.code,
                                "message": error.message,
                            }
                            for error in rejected.errors
                        ],
                        default=str,
                    ),
                }
            )
