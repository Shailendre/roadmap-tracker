"""ORM models (data-model.md). Each phase adds its tables with its own migration:
0000 learner, ai_job, ai_spend, event · 0001 availability, slots, holidays · 0002 roadmap ·
0003 station, mission · 0004 policy · 0005 plan, plan_item · 0006 instructor, teaching_note."""

import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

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
    # Profile (T033, SC-1, G1, Q3). Times are local wall times read with `tz`.
    tz: Mapped[str] = mapped_column(Text, server_default="UTC")
    learner_type: Mapped[str | None] = mapped_column(
        Enum("professional", "student", "both", name="learner_type")
    )
    wake_time: Mapped[time] = mapped_column(server_default=text("'07:00'"))
    quiet_start: Mapped[time] = mapped_column(server_default=text("'22:30'"))
    after_work_gap_min: Mapped[int] = mapped_column(server_default="30")


class Availability(_Row, Base):
    """One version of the learner's week (IN-4: shared by all roadmaps). Never edited:
    each save is a new version, so past plans keep the week they were made with."""

    __tablename__ = "availability"
    __table_args__ = (
        UniqueConstraint("learner_id", "version", name="uq_availability_learner_id_version"),
        CheckConstraint("pattern_weeks BETWEEN 1 AND 4", name="pattern_weeks"),
    )
    learner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("learner.id", ondelete="CASCADE"))
    version: Mapped[int]
    effective_from: Mapped[date]
    pattern_weeks: Mapped[int] = mapped_column(server_default="1")
    pattern_anchor: Mapped[date]


class WorkBlockRow(_Row, Base):
    __tablename__ = "work_block"
    __table_args__ = (
        CheckConstraint("week_index BETWEEN 0 AND 3", name="week_index"),
        CheckConstraint("weekday BETWEEN 0 AND 6", name="weekday"),
        CheckConstraint("commute_before_min >= 0 AND commute_after_min >= 0", name="commute"),
    )
    availability_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("availability.id", ondelete="CASCADE"), index=True
    )
    week_index: Mapped[int] = mapped_column(server_default="0")
    weekday: Mapped[int]
    start_local: Mapped[time]
    end_local: Mapped[time]
    commute_before_min: Mapped[int] = mapped_column(server_default="0")
    commute_after_min: Mapped[int] = mapped_column(server_default="0")
    late_until: Mapped[time | None]


class CommitmentRow(_Row, Base):
    __tablename__ = "commitment"
    __table_args__ = (
        CheckConstraint("week_index IS NULL OR week_index BETWEEN 0 AND 3", name="week_index"),
        CheckConstraint("weekday BETWEEN 0 AND 6", name="weekday"),
    )
    availability_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("availability.id", ondelete="CASCADE"), index=True
    )
    week_index: Mapped[int | None]
    weekday: Mapped[int]
    start_local: Mapped[time]
    end_local: Mapped[time]
    label: Mapped[str | None] = mapped_column(Text)  # optional, never required (PQ-1)


class Slot(_Row, Base):
    """A study slot as an implementation intention (MO-2). Only `confirmed` slots are
    used by the plan (SC-5)."""

    __tablename__ = "slot"
    __table_args__ = (
        CheckConstraint("week_index IS NULL OR week_index BETWEEN 0 AND 3", name="week_index"),
        CheckConstraint("length_min BETWEEN 10 AND 240", name="length_min"),
        CheckConstraint("cardinality(weekdays) BETWEEN 1 AND 7", name="weekdays"),
    )
    learner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("learner.id", ondelete="CASCADE"), index=True
    )
    day_type: Mapped[str] = mapped_column(Enum("working", "free", name="day_type"))
    weekdays: Mapped[list[int]] = mapped_column(ARRAY(Integer))
    week_index: Mapped[int | None]  # None = every week of the shift pattern
    start_local: Mapped[time]
    length_min: Mapped[int]
    cue: Mapped[str | None] = mapped_column(Text)
    place: Mapped[str | None] = mapped_column(Text)
    state: Mapped[str] = mapped_column(
        Enum("suggested", "confirmed", "retired", name="slot_state"), server_default="suggested"
    )


class Holiday(_Row, Base):
    """A holiday or leave makes the date a free day (LJ-2)."""

    __tablename__ = "holiday"
    __table_args__ = (UniqueConstraint("learner_id", "date", name="uq_holiday_learner_id_date"),)
    learner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("learner.id", ondelete="CASCADE"))
    date: Mapped[date]
    kind: Mapped[str] = mapped_column(Enum("holiday", "leave", name="holiday_kind"))


ROADMAP_STATES = ("draft", "active", "inactive", "archived")


class Roadmap(_Row, Base):
    """What the learner brings (FR-003): text kept exactly as pasted, plus the goal,
    the optional details, the kind, and the why and identity, which are never invented
    (MO-1). It also holds the lifetime AI cap and the running spend (D7)."""

    __tablename__ = "roadmap"
    __table_args__ = (
        # Exactly one active roadmap per learner (RM-9).
        Index(
            "uq_roadmap_one_active",
            "learner_id",
            unique=True,
            postgresql_where=text("state = 'active'"),
        ),
        CheckConstraint("ai_cap_usd >= 0", name="ai_cap_usd"),
        CheckConstraint("budget_amount IS NULL OR budget_amount >= 0", name="budget_amount"),
        CheckConstraint(
            "(budget_amount IS NULL) OR (budget_currency IS NOT NULL)", name="budget_currency"
        ),
    )
    learner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("learner.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str | None] = mapped_column(Text)
    goal: Mapped[str] = mapped_column(Text)
    raw_input: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Enum("technical", "other", name="roadmap_kind"))
    skills: Mapped[str | None] = mapped_column(Text)
    background: Mapped[str | None] = mapped_column(Text)
    interests: Mapped[str | None] = mapped_column(Text)
    budget_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    budget_currency: Mapped[str | None] = mapped_column(CHAR(3))
    target_date: Mapped[date | None]
    why: Mapped[str | None] = mapped_column(Text)
    identity_statement: Mapped[str | None] = mapped_column(Text)
    state: Mapped[str] = mapped_column(
        Enum(*ROADMAP_STATES, name="roadmap_state"), server_default="draft"
    )
    ai_cap_usd: Mapped[Decimal] = mapped_column(Numeric(10, 4), server_default="10")
    ai_spent_usd: Mapped[Decimal] = mapped_column(Numeric(12, 6), server_default="0")
    ai_warned_80: Mapped[bool] = mapped_column(server_default="false")
    accepted_plan_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("plan.id", ondelete="SET NULL", use_alter=True, name="fk_roadmap_accepted_plan")
    )
    # Bumped by every structure save; a stale PUT gets 409 (design §9).
    structure_version: Mapped[int] = mapped_column(server_default="0")


MISSION_STATES = ("planned", "in_progress", "done_unproven", "proven", "removed")


class Station(_Row, Base):
    """An ordered group of missions that ends with a showable project (RM-6)."""

    __tablename__ = "station"
    __table_args__ = (
        UniqueConstraint(
            "roadmap_id",
            "position",
            name="uq_station_position",
            deferrable=True,
            initially="DEFERRED",
        ),
        CheckConstraint("position >= 0", name="position"),
    )
    roadmap_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("roadmap.id", ondelete="CASCADE"))
    position: Mapped[int]
    title: Mapped[str] = mapped_column(Text)
    project_title: Mapped[str] = mapped_column(Text)
    project_description: Mapped[str] = mapped_column(Text, server_default="")
    missions: Mapped[list["Mission"]] = relationship(
        order_by="Mission.position", lazy="raise", passive_deletes=True
    )


class Mission(_Row, Base):
    """One session's work, with a 10-minute version and a clear finish (RM-5).
    Durations are estimated until sessions measure them (IN-9)."""

    __tablename__ = "mission"
    __table_args__ = (
        UniqueConstraint(
            "station_id",
            "position",
            name="uq_mission_position",
            deferrable=True,
            initially="DEFERRED",
        ),
        CheckConstraint("position >= 0", name="position"),
        CheckConstraint("est_minutes BETWEEN 5 AND 600", name="est_minutes"),
    )
    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("roadmap.id", ondelete="CASCADE"), index=True
    )
    station_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("station.id", ondelete="CASCADE"))
    position: Mapped[int]
    title: Mapped[str] = mapped_column(Text)
    full_version: Mapped[str] = mapped_column(Text)
    ten_min_version: Mapped[str] = mapped_column(Text)
    finish_criteria: Mapped[str] = mapped_column(Text)
    est_minutes: Mapped[int]
    duration_basis: Mapped[str] = mapped_column(
        Enum("estimated", "measured", name="duration_basis"), server_default="estimated"
    )
    optional: Mapped[bool] = mapped_column(server_default="false")
    state: Mapped[str] = mapped_column(
        Enum(*MISSION_STATES, name="mission_state"), server_default="planned"
    )
    done_at: Mapped[datetime | None]
    proven_at: Mapped[datetime | None]


class PolicyRow(_Row, Base):
    """One version of a roadmap's learning plan policy (FR-005, PP-6). A draft has one
    version with no start; a live roadmap gains a version per change, starting tomorrow.
    Never edited once its start has passed. Slots are not here (D23)."""

    __tablename__ = "policy"
    __table_args__ = (
        UniqueConstraint("roadmap_id", "version", name="uq_policy_roadmap_id_version"),
        CheckConstraint("working_target_min BETWEEN 10 AND 240", name="working_target_min"),
        CheckConstraint("free_target_min BETWEEN 10 AND 240", name="free_target_min"),
        CheckConstraint("skip_allowance >= 0", name="skip_allowance"),
        CheckConstraint(
            "streak_rule <> 'c_no_allowance' OR skip_allowance = 0", name="rule_c_no_allowance"
        ),
        CheckConstraint("learning_factor BETWEEN 1 AND 3", name="learning_factor"),
    )
    roadmap_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("roadmap.id", ondelete="CASCADE"))
    version: Mapped[int]
    effective_from: Mapped[date | None]
    working_target_min: Mapped[int]
    free_target_min: Mapped[int]
    skip_allowance: Mapped[int]
    skip_period: Mapped[str] = mapped_column(Enum("week", "month", "roadmap", name="skip_period"))
    streak_rule: Mapped[str] = mapped_column(
        Enum("a_allowance_holds", "b_every_miss_resets", "c_no_allowance", name="streak_rule")
    )
    quiz_floor: Mapped[bool]
    learning_factor: Mapped[Decimal] = mapped_column(Numeric(3, 2))
    assume_skips_used: Mapped[bool]


class Plan(_Row, Base):
    """A fixed plan (FR-008): the estimate made authoritative on Accept. Unit 001 reads
    its items to know today's mission. Never edited; a change makes a new version."""

    __tablename__ = "plan"
    __table_args__ = (
        UniqueConstraint("roadmap_id", "version", name="uq_plan_roadmap_id_version"),
        CheckConstraint("finish_date >= start_date", name="dates"),
        CheckConstraint("total_minutes > 0 AND session_count > 0", name="totals"),
    )
    roadmap_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("roadmap.id", ondelete="CASCADE"))
    version: Mapped[int]
    policy_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("policy.id"))
    availability_version: Mapped[int]
    start_date: Mapped[date]
    finish_date: Mapped[date]
    total_minutes: Mapped[int]
    session_count: Mapped[int]
    status: Mapped[str] = mapped_column(
        Enum("draft", "accepted", "superseded", name="plan_status"), server_default="draft"
    )


class PlanItem(_Row, Base):
    """One mission's share of one day (design §4.7)."""

    __tablename__ = "plan_item"
    __table_args__ = (
        UniqueConstraint("plan_id", "date", "seq", name="uq_plan_item_plan_id_date_seq"),
        CheckConstraint("minutes > 0", name="minutes"),
    )
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("plan.id", ondelete="CASCADE"))
    date: Mapped[date]
    seq: Mapped[int]
    mission_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("mission.id", ondelete="CASCADE"), index=True
    )
    minutes: Mapped[int]
    day_type: Mapped[str] = mapped_column(
        Enum("working", "free", name="day_type", create_type=False)
    )


TONES = ("gentle", "balanced", "strict")
NOTE_KINDS = ("goal", "background", "why", "identity", "weak_spot", "decision")


class Instructor(_Row, Base):
    """The roadmap's named instructor and tone (IN-1, IN-2, IN-5). The row may exist
    before a name is chosen, to keep the AI suggestions (asked once, paid once)."""

    __tablename__ = "instructor"
    __table_args__ = (
        CheckConstraint("name IS NULL OR char_length(name) BETWEEN 1 AND 60", name="name"),
    )
    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("roadmap.id", ondelete="CASCADE"), unique=True
    )
    name: Mapped[str | None] = mapped_column(Text)
    tone: Mapped[str] = mapped_column(Enum(*TONES, name="tone"), server_default="balanced")
    suggestions: Mapped[list[dict[str, str]] | None] = mapped_column(JSONB)


class TeachingNote(_Row, Base):
    """What the instructor knows about this learner for this roadmap (IN-3, MO-1).
    Free text: never logged and never put in an event (constitution IV)."""

    __tablename__ = "teaching_note"
    instructor_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("instructor.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(Enum(*NOTE_KINDS, name="note_kind"))
    text: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(Enum("learner", "system", name="note_source"))


class AiJob(_Row, Base):
    __tablename__ = "ai_job"
    __table_args__ = (Index("ix_ai_job_status_created_at", "status", "created_at"),)

    learner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("learner.id", ondelete="CASCADE"), index=True
    )
    roadmap_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("roadmap.id", ondelete="CASCADE"), index=True
    )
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
    roadmap_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("roadmap.id", ondelete="CASCADE"), index=True
    )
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
