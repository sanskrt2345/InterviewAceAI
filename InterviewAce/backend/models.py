"""Database tables."""
from datetime import datetime, timezone

from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class InterviewSession(Base):
    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    candidate_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(200), index=True)
    job_role: Mapped[str] = mapped_column(String(100))
    difficulty: Mapped[str] = mapped_column(String(20))
    num_questions: Mapped[int]
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[str] = mapped_column(String(40), default=utc_now)
    ended_at: Mapped[str | None] = mapped_column(String(40))
    report: Mapped[dict | None] = mapped_column(JSON)

    questions: Mapped[list["Question"]] = relationship(
        order_by="Question.number", cascade="all, delete-orphan"
    )


class Question(Base):
    __tablename__ = "questions"
    # Stops two simultaneous requests from creating the same question twice.
    __table_args__ = (UniqueConstraint("session_id", "number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), index=True)
    number: Mapped[int]
    text: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(20))  # "technical" or "hr"
    is_follow_up: Mapped[bool] = mapped_column(default=False)
    keywords: Mapped[list] = mapped_column(JSON)
    answer_text: Mapped[str | None] = mapped_column(Text)
    analysis: Mapped[dict | None] = mapped_column(JSON)
    answered_at: Mapped[str | None] = mapped_column(String(40))


class QuestionSource(Base):
    """A separate table, so existing databases need no migration."""
    __tablename__ = "question_sources"

    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), primary_key=True)
    source: Mapped[str] = mapped_column(String(20))


class Resume(Base):
    """Structured resume summary of a session (a separate table, so no migration is needed)."""
    __tablename__ = "resumes"

    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), primary_key=True)
    filename: Mapped[str] = mapped_column(String(200))
    source: Mapped[str] = mapped_column(String(20))  # "gemini" or "basic"
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[str] = mapped_column(String(40), default=utc_now)
