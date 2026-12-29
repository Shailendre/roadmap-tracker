"""T008: repository base. Repositories take a session and never commit:
the service that owns the unit of work commits once (one transaction per use case)."""

import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Learner


class Repo:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session


class LearnerRepo(Repo):
    async def get_or_create(self, auth_user_id: uuid.UUID) -> Learner:
        """Race-safe: two first requests at once still create exactly one learner."""
        await self.session.execute(
            insert(Learner)
            .values(auth_user_id=auth_user_id)
            .on_conflict_do_nothing(index_elements=[Learner.auth_user_id])
        )
        return (
            await self.session.execute(select(Learner).where(Learner.auth_user_id == auth_user_id))
        ).scalar_one()
