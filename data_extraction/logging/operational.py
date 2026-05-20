"""Dual file/DB operational logging."""

from __future__ import annotations

from datetime import datetime
import json
import logging
from typing import Any

from data_extraction.models import target_schema


def log_event(
    logger: logging.Logger,
    *,
    level: str,
    event_type: str,
    message: str,
    db_session=None,
    username: str | None = None,
    **fields: Any,
) -> None:
    payload = {
        "event_type": event_type,
        "message": message,
        **fields,
    }
    file_message = json.dumps(payload, default=str)
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.log(numeric_level, file_message)

    if db_session is None:
        return

    try:
        db_session.add(
            target_schema.Log(
                date_time=datetime.now(),
                level=level.upper(),
                message=file_message,
                username=username,
            )
        )
        db_session.commit()
    except Exception as exc:
        try:
            db_session.rollback()
        except Exception:
            pass
        logger.error(
            "DB logging failed for event_type=%s: %s",
            event_type,
            exc,
        )

