"""T063: 300 missions over about two years: estimate + fixes < 200 ms (US5-3, SC-006)."""

import time as clock
from datetime import date, timedelta

from app.domain.estimator import PlanMission, estimate
from app.domain.fixes import fixes
from app.domain.policy import Policy
from tests.unit.domain.test_estimator import CAL, MON


def test_300_missions_over_two_years_in_under_200_ms() -> None:
    missions = [PlanMission(f"m{i}", 75, title=f"Mission {i}") for i in range(300)]
    policy = Policy()
    first = estimate(missions, policy, CAL, start=MON)
    assert first.finish_date - MON > timedelta(days=365)  # really a long plan
    target = first.finish_date - timedelta(days=60)
    best = float("inf")
    for _ in range(3):  # best of three: ignore a cold start
        t0 = clock.perf_counter()
        estimate(missions, policy, CAL, start=MON)
        out = fixes(missions, policy, CAL, start=MON, target=target)
        best = min(best, clock.perf_counter() - t0)
    assert out
    assert best < 0.2, f"{best * 1000:.0f} ms"


def test_start_is_a_monday() -> None:
    assert MON == date(2027, 1, 4)
