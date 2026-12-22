from datetime import date, datetime
from uuid import UUID

from sqlalchemy import Date, ForeignKey, Integer, Text, text
from sqlalchemy.dialects.postgresql import ENUM, TIMESTAMP
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Maps existing PostgreSQL objects managed by Prisma Migrate."""


class Work(Base):
    __tablename__ = "works"
    __table_args__ = {"schema": "public"}

    id: Mapped[UUID] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    original_release_date: Mapped[date | None] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True, precision=3), server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True, precision=3))
    review_status: Mapped[str | None] = mapped_column(
        ENUM("pending", "deferred", "skipped", "resolved", name="ReviewStatus",
             schema="public", create_type=False)
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True, precision=3))
    review_after: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True, precision=3))
    recordings: Mapped[list["Recording"]] = relationship(back_populates="work", lazy="raise")


class Recording(Base):
    __tablename__ = "recordings"
    __table_args__ = {"schema": "public"}

    id: Mapped[UUID] = mapped_column(primary_key=True)
    work_id: Mapped[UUID] = mapped_column(
        ForeignKey("public.works.id", ondelete="RESTRICT", onupdate="CASCADE")
    )
    title: Mapped[str | None] = mapped_column(Text)
    version_label: Mapped[str | None] = mapped_column(Text)
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    release_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True, precision=3), server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True, precision=3))
    work: Mapped[Work] = relationship(back_populates="recordings", lazy="raise")
