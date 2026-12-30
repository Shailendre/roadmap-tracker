"""Shared route dependencies."""

from collections.abc import AsyncIterator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.time import Clock


async def db_session(request: Request) -> AsyncIterator[AsyncSession]:
    """One session per request. Handlers commit explicitly; anything else rolls back."""
    async with request.app.state.sessionmaker() as session:
        yield session


def clock(request: Request) -> Clock:
    c: Clock = request.app.state.container.clock
    return c
