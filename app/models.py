from time import time
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Website(Base):
    __tablename__ = "websites"
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    url: Mapped[str] = mapped_column(unique=True)
    status: Mapped[str] = mapped_column(default="UNKNOWN")


class CheckResult(Base):
    __tablename__ = "check_results"

    id: Mapped[int] = mapped_column(primary_key=True)

    website_id: Mapped[int] = mapped_column(
        ForeignKey("websites.id", ondelete="CASCADE"),
        index=True
    )

    status: Mapped[str]
    status_code: Mapped[int | None]
    response_ms: Mapped[float | None]
    checked_at: Mapped[float] = mapped_column(default=time)
    error: Mapped[str | None]


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(primary_key=True)

    website_id: Mapped[int] = mapped_column(
        ForeignKey("websites.id", ondelete="CASCADE"),
        index=True
    )

    started_at: Mapped[float]
    ended_at: Mapped[float | None]
    reason: Mapped[str]