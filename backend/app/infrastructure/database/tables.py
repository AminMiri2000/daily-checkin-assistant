"""Database tables. Migrations are created from these definitions."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, MetaData, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Fixed naming rules keep constraint names the same on every database.
_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=_NAMING_CONVENTION)


class CheckInRow(Base):
    """Current state of one conversation."""

    __tablename__ = "check_ins"
    # Makes finding a patient's last check-in fast, however many there are.
    __table_args__ = (Index("ix_check_ins_patient_id_created_at", "patient_id", "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    # A random ID kept in the patient's browser. It holds no personal details.
    patient_id: Mapped[UUID | None]
    status: Mapped[str] = mapped_column(Text)
    # JSON, so adding a question to questions.yaml needs no database change.
    answers: Mapped[dict[str, Any]] = mapped_column(JSONB)
    asked_again: Mapped[list[str]] = mapped_column(JSONB)
    care_team_questions: Mapped[list[str]] = mapped_column(JSONB, server_default="[]")
    previous: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default="{}")
    # Goes up by one on every save. If two servers handle the same check-in at once,
    # the second save fails instead of silently overwriting the first.
    version: Mapped[int] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class MessageRow(Base):
    """One line of the chat, in order."""

    __tablename__ = "messages"
    __table_args__ = (UniqueConstraint("check_in_id", "position"),)

    # The browser creates the ID of a patient message, so a resend is recognised.
    id: Mapped[UUID] = mapped_column(primary_key=True)
    check_in_id: Mapped[UUID] = mapped_column(ForeignKey("check_ins.id", ondelete="CASCADE"))
    position: Mapped[int]
    author: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
