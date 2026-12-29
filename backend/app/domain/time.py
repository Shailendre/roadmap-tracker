"""Time rules (constitution VI, research R12). Pure: no I/O, no system clock.

Rules: store instants in UTC; keep slots as a local wall time plus an IANA zone;
compute the instant per date. A nonexistent local time (DST gap) moves to the next
valid minute; an ambiguous one (DST overlap) takes the first occurrence.
"""

from datetime import UTC, date, datetime, time, timedelta
from typing import Protocol
from zoneinfo import ZoneInfo

_MAX_GAP_MINUTES = 180


class Clock(Protocol):
    def now(self) -> datetime:
        """The current instant, timezone-aware, in UTC."""
        ...


def _exists(local: datetime) -> bool:
    round_trip = local.astimezone(UTC).astimezone(local.tzinfo)
    return round_trip.replace(tzinfo=None) == local.replace(tzinfo=None)


def local_to_instant(day: date, wall: time, tz: str) -> datetime:
    """The UTC instant at which `wall` happens on `day` in zone `tz`."""
    zone = ZoneInfo(tz)
    local = datetime.combine(day, wall, tzinfo=zone).replace(fold=0)  # fold=0: first occurrence
    for _ in range(_MAX_GAP_MINUTES):
        if _exists(local):
            return local.astimezone(UTC)
        local += timedelta(minutes=1)  # inside a DST gap: move to the next valid minute
    raise ValueError(f"no valid local time near {day} {wall} in {tz}")


def local_date(instant: datetime, tz: str) -> date:
    """The learner's local calendar date for a UTC instant."""
    if instant.tzinfo is None:
        raise ValueError("instant must be timezone-aware")
    return instant.astimezone(ZoneInfo(tz)).date()
