"""Validation result objects."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ValidationError:
    row_index: int
    column: str | None
    code: str
    message: str


@dataclass(frozen=True)
class RejectedRecord:
    row_index: int
    record: dict[str, Any]
    errors: tuple[ValidationError, ...]


@dataclass(frozen=True)
class ValidationResult:
    valid_records: list[dict[str, Any]]
    rejected_records: list[RejectedRecord]
    errors: list[ValidationError]

