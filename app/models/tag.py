"""NFC tag and its history (A-07, A-11)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Tag(Base):
    """The NFC sticker itself; carries only a fixed ID."""

    __tablename__ = "tag"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class TagAssignment(Base):
    """History tag -> roll; exactly one open entry per tag (A-11)."""

    __tablename__ = "tag_assignment"

    id: Mapped[int] = mapped_column(primary_key=True)
    tag_id: Mapped[str] = mapped_column(ForeignKey("tag.id"))
    item_id: Mapped[int] = mapped_column(ForeignKey("item.id"))
    assigned_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    unassigned_at: Mapped[datetime | None] = mapped_column(nullable=True)

    tag: Mapped[Tag] = relationship()
    item: Mapped["Item"] = relationship()
