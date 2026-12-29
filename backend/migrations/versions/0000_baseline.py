"""Baseline: learner (identity only), ai_job, ai_spend, event (T008, T022, T024).

Revision ID: 0000
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0000"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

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
TZ = sa.DateTime(timezone=True)


def _row() -> list[sa.Column]:  # type: ignore[type-arg]
    return [
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", TZ, server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", TZ, server_default=sa.text("now()"), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "learner",
        *_row(),
        sa.Column("auth_user_id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_learner")),
        sa.UniqueConstraint("auth_user_id", name=op.f("uq_learner_auth_user_id")),
    )
    op.create_table(
        "ai_job",
        *_row(),
        sa.Column("learner_id", sa.Uuid(), nullable=False),
        sa.Column("roadmap_id", sa.Uuid(), nullable=True),
        sa.Column("kind", sa.Enum(*JOB_KINDS, name="job_kind"), nullable=False),
        sa.Column("status", sa.Enum(*JOB_STATUSES, name="job_status"), nullable=False),
        sa.Column("model", sa.Text(), nullable=True),
        sa.Column("schema_version", sa.Text(), nullable=True),
        sa.Column("input_hash", sa.Text(), nullable=True),
        sa.Column("payload", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.Column("progress", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.Column("result", postgresql.JSONB(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("est_cost_usd", sa.Numeric(10, 4), nullable=True),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("locked_by", sa.Text(), nullable=True),
        sa.Column("heartbeat_at", TZ, nullable=True),
        sa.Column("started_at", TZ, nullable=True),
        sa.Column("finished_at", TZ, nullable=True),
        sa.ForeignKeyConstraint(
            ["learner_id"],
            ["learner.id"],
            name=op.f("fk_ai_job_learner_id_learner"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_job")),
    )
    op.create_index(op.f("ix_ai_job_learner_id"), "ai_job", ["learner_id"])
    op.create_index("ix_ai_job_status_created_at", "ai_job", ["status", "created_at"])
    op.create_table(
        "ai_spend",
        *_row(),
        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("roadmap_id", sa.Uuid(), nullable=True),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("input_tokens", sa.Integer(), server_default="0", nullable=False),
        sa.Column("output_tokens", sa.Integer(), server_default="0", nullable=False),
        sa.Column("cache_read_tokens", sa.Integer(), server_default="0", nullable=False),
        sa.Column("cache_write_tokens", sa.Integer(), server_default="0", nullable=False),
        sa.Column("cost_usd", sa.Numeric(12, 6), nullable=False),
        sa.ForeignKeyConstraint(
            ["job_id"], ["ai_job.id"], name=op.f("fk_ai_spend_job_id_ai_job"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_spend")),
    )
    op.create_index(op.f("ix_ai_spend_job_id"), "ai_spend", ["job_id"])
    op.create_index(op.f("ix_ai_spend_roadmap_id"), "ai_spend", ["roadmap_id"])
    op.create_table(
        "event",
        *_row(),
        sa.Column("learner_id", sa.Uuid(), nullable=False),
        sa.Column("type", sa.Text(), nullable=False),
        sa.Column("ts", TZ, nullable=False),
        sa.Column("attrs", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.ForeignKeyConstraint(
            ["learner_id"],
            ["learner.id"],
            name=op.f("fk_event_learner_id_learner"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_event")),
    )
    op.create_index("ix_event_learner_id_ts", "event", ["learner_id", "ts"])
    # Append-only: refuse UPDATE. DELETE stays possible so deleting a learner cascades (PQ-4).
    op.execute(
        "CREATE FUNCTION event_append_only() RETURNS trigger LANGUAGE plpgsql AS "
        "$$ BEGIN RAISE EXCEPTION 'event is append-only'; END $$"
    )
    op.execute(
        "CREATE TRIGGER event_no_update BEFORE UPDATE ON event "
        "FOR EACH ROW EXECUTE FUNCTION event_append_only()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS event_no_update ON event")
    op.execute("DROP FUNCTION IF EXISTS event_append_only()")
    op.drop_table("event")
    op.drop_table("ai_spend")
    op.drop_table("ai_job")
    op.drop_table("learner")
    sa.Enum(name="job_status").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="job_kind").drop(op.get_bind(), checkfirst=True)
