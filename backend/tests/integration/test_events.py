"""T024: append-only events for the metrics (design §8), without personal text."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.adapters.clock import FrozenClock
from app.db.repo import LearnerRepo
from app.events import EventEmitter

T0 = datetime(2027, 1, 4, 14, 30, tzinfo=UTC)


async def test_emit_appends_a_row(sessionmaker: async_sessionmaker) -> None:  # type: ignore[type-arg]
    async with sessionmaker() as s:
        learner = await LearnerRepo(s).get_or_create(uuid.uuid4())
        await EventEmitter(s, FrozenClock(T0)).emit(
            learner.id, "roadmap.activated", roadmap_id=str(uuid.uuid4()), stations=4
        )
        await s.commit()
        row = (await s.execute(text("SELECT type, ts, attrs FROM event"))).one()
    assert row.type == "roadmap.activated"
    assert row.ts == T0
    assert row.attrs["stations"] == 4


async def test_events_cannot_be_updated(sessionmaker: async_sessionmaker) -> None:  # type: ignore[type-arg]
    async with sessionmaker() as s:
        learner = await LearnerRepo(s).get_or_create(uuid.uuid4())
        await EventEmitter(s, FrozenClock(T0)).emit(learner.id, "x")
        await s.commit()
        with pytest.raises(DBAPIError, match="append-only"):
            await s.execute(text("UPDATE event SET type = 'y'"))


@pytest.mark.parametrize(
    "attrs",
    [
        {"note": "a" * 65},  # free text is not a metric
        {"nested": {"a": 1}},
    ],
)
async def test_attrs_must_be_small_scalars(attrs: dict[str, object]) -> None:
    emitter = EventEmitter(None, FrozenClock(T0))  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        await emitter.emit(uuid.uuid4(), "x", **attrs)
