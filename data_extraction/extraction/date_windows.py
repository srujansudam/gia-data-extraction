"""Date-window parameter helpers for extraction jobs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta


@dataclass(frozen=True)
class DateWindowParameters:
    from_date: date
    to_date: date
    run_date: date | None = None

    def as_bind_parameters(self) -> dict[str, object]:
        return {
            "from_date": self.from_date.isoformat(),
            "to_date": self.to_date.isoformat(),
            "from_datetime": datetime.combine(self.from_date, time.min),
            "to_datetime": datetime.combine(self.to_date + timedelta(days=1), time.min),
            "run_date": self.run_date.isoformat() if self.run_date else None,
        }


def build_date_window_parameters(
    *,
    mode: str,
    from_date: date | str | None = None,
    to_date: date | str | None = None,
    run_date: date | str | None = None,
    parameter_overrides: dict[str, object] | None = None,
) -> dict[str, object]:
    if mode == "daily":
        parsed_run_date = _parse_date(run_date, "run_date")
        window = DateWindowParameters(
            from_date=parsed_run_date,
            to_date=parsed_run_date,
            run_date=parsed_run_date,
        )
    elif mode == "backfill":
        window = DateWindowParameters(
            from_date=_parse_date(from_date, "from_date"),
            to_date=_parse_date(to_date, "to_date"),
        )
    else:
        raise ValueError(f"Unsupported extraction mode for date window: {mode}")

    parameters = window.as_bind_parameters()
    parameters.update(parameter_overrides or {})
    return parameters


def _parse_date(value: date | str | None, name: str) -> date:
    if value is None:
        raise ValueError(f"Missing required date parameter: {name}")
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)

