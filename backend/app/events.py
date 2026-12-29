"""T024: append-only event log for the metrics (design §8, aidlc/operations).

Attributes must be small scalars: IDs, counts, flags, short codes. Free text such as
notes, roadmap text or reasons never goes in an event (constitution IV). The emitter
writes in the caller's transaction, so an event exists only if its change committed.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Event
from app.domain.time import Clock

MAX_STR = 64
Scalar = str | int | float | bool | None


def _check(attrs: dict[str, object]) -> dict[str, Scalar]:
    for key, value in attrs.items():
        if not isinstance(value, str | int | float | bool | None):
            raise ValueError(f"event attr {key!r} must be a scalar")
        if isinstance(value, str) and len(value) > MAX_STR:
            raise ValueError(f"event attr {key!r} looks like free text")
    return attrs  # type: ignore[return-value]


class EventEmitter:
    def __init__(self, session: AsyncSession, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    async def emit(self, learner_id: uuid.UUID, type_: str, **attrs: object) -> None:
        checked = _check(attrs)
        self._session.add(
            Event(learner_id=learner_id, type=type_, ts=self._clock.now(), attrs=checked)
        )
        await self._session.flush()
