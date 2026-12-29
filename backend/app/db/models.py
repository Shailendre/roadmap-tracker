"""ORM models. Phase 2 baseline: learner (identity only), ai_job, ai_spend, event.
Later units add columns and tables with their own migrations (data-model.md).
`roadmap_id` columns get their foreign key when the roadmap table arrives (0002)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Enum, ForeignKey, Index, Numeric, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

JOB_KINDS = ("breakdown", "instructor_names", "plan_change", "deep_analysis", "gap_sources")
JOB_STATUSES = (
    "estimating",
    "awaiting_confirm",
    "queued",
    "running",
    "succeeded",
    "failed",
    "cancelled",
    "blocked_cap",
)


class _Row:
    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, server_default=func.gen_random_uuid()
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class Learner(_Row, Base):
    __tablename__ = "learner"
    auth_user_id: Mapped[uuid.UUID] = mapped_column(unique=True)  # Supabase Auth `sub`; no email


class AiJob(_Row, Base):
    __tablename__ = "ai_job"
    __table_args__ = (Index("ix_ai_job_status_created_at", "status", "created_at"),)

    learner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("learner.id", ondelete="CASCADE"), index=True
    )
    roadmap_id: Mapped[uuid.UUID | None]
    kind: Mapped[str] = mapped_column(Enum(*JOB_KINDS, name="job_kind"))
    status: Mapped[str] = mapped_column(Enum(*JOB_STATUSES, name="job_status"))
    model: Mapped[str | None] = mapped_column(Text)
    schema_version: Mapped[str | None] = mapped_column(Text)
    input_hash: Mapped[str | None] = mapped_column(Text)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default="{}")
    progress: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default="{}")
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error: Mapped[str | None] = mapped_column(Text)
    est_cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    attempts: Mapped[int] = mapped_column(server_default="0")
    locked_by: Mapped[str | None] = mapped_column(Text)
    heartbeat_at: Mapped[datetime | None]
    started_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]


class AiSpend(_Row, Base):
    __tablename__ = "ai_spend"

    job_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("ai_job.id", ondelete="CASCADE"), index=True
    )
    roadmap_id: Mapped[uuid.UUID | None] = mapped_column(index=True)
    model: Mapped[str] = mapped_column(Text)
    input_tokens: Mapped[int] = mapped_column(server_default="0")
    output_tokens: Mapped[int] = mapped_column(server_default="0")
    cache_read_tokens: Mapped[int] = mapped_column(server_default="0")
    cache_write_tokens: Mapped[int] = mapped_column(server_default="0")
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(12, 6))


class Event(_Row, Base):
    """Append-only (an UPDATE is refused by a trigger); deleted only by cascade."""

    __tablename__ = "event"
    __table_args__ = (Index("ix_event_learner_id_ts", "learner_id", "ts"),)

    learner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("learner.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(Text)
    ts: Mapped[datetime]
    attrs: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default="{}")
