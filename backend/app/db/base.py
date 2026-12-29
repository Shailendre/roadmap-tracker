"""Declarative base. Every ORM model (T008 onwards) inherits from `Base`,
so Alembic autogenerate and `alembic check` see the full schema."""

from datetime import datetime

from sqlalchemy import DateTime, MetaData
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    # Every instant is stored as timestamptz (UTC), constitution VI.
    type_annotation_map = {datetime: DateTime(timezone=True)}  # noqa: RUF012
