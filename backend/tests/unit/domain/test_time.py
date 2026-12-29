"""T013: clock port and DST-safe local-time rules (constitution VI, research R12)."""

from datetime import UTC, date, datetime, time, timedelta

import pytest

from app.adapters.clock import FrozenClock, SystemClock
from app.domain.time import local_date, local_to_instant


def test_system_clock_is_timezone_aware_utc() -> None:
    now = SystemClock().now()
    assert now.tzinfo is not None
    assert now.utcoffset() == timedelta(0)


def test_frozen_clock_can_be_advanced() -> None:
    clock = FrozenClock(datetime(2027, 1, 4, 14, 0, tzinfo=UTC))
    clock.advance(minutes=90)
    assert clock.now() == datetime(2027, 1, 4, 15, 30, tzinfo=UTC)


def test_frozen_clock_rejects_naive_datetimes() -> None:
    with pytest.raises(ValueError):
        FrozenClock(datetime(2027, 1, 4, 14, 0))


def test_local_to_instant_in_a_zone_without_dst() -> None:
    # 8:30 pm in Kolkata (UTC+5:30) is 15:00 UTC
    assert local_to_instant(date(2027, 1, 4), time(20, 30), "Asia/Kolkata") == datetime(
        2027, 1, 4, 15, 0, tzinfo=UTC
    )


def test_nonexistent_local_time_moves_to_next_valid_minute() -> None:
    # London springs forward 2027-03-28 01:00 → 02:00; 01:30 does not exist
    instant = local_to_instant(date(2027, 3, 28), time(1, 30), "Europe/London")
    assert instant == datetime(2027, 3, 28, 1, 0, tzinfo=UTC)  # = 02:00 BST


def test_ambiguous_local_time_takes_the_first_occurrence() -> None:
    # London falls back 2027-10-31 02:00 → 01:00; 01:30 happens twice
    instant = local_to_instant(date(2027, 10, 31), time(1, 30), "Europe/London")
    assert instant == datetime(2027, 10, 31, 0, 30, tzinfo=UTC)  # 01:30 BST, the first one


def test_same_wall_time_across_dst_change() -> None:
    before = local_to_instant(date(2027, 3, 27), time(20, 30), "Europe/London")
    after = local_to_instant(date(2027, 3, 28), time(20, 30), "Europe/London")
    assert after - before == timedelta(hours=23)  # wall clock unchanged, one hour lost


def test_local_date_uses_the_learners_zone() -> None:
    # 20:00 UTC on 4 Jan is already 5 Jan in Kolkata
    assert local_date(datetime(2027, 1, 4, 20, 0, tzinfo=UTC), "Asia/Kolkata") == date(2027, 1, 5)
