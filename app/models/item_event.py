"""History of a roll (Verlauf je Rolle, E-285; A-32 log of relocations).

One row per thing that happened to a roll. Values are kept as text, as
they were at that moment (a location may be renamed or deleted later).
Tag assignments and inventory finds are not repeated here - they have
their own timestamps already (tag_assignment, inventory_find) and are
read from there when the history is shown (app/core/verlauf.py)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class ItemEvent(Base):
    __tablename__ = "item_event"

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("item.id"), index=True)
    at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    # What happened - one of verlauf.ARTEN ("erfasst", "umgelagert", ...).
    kind: Mapped[str] = mapped_column(String(30))
    # Before and after, as shown ("Stuttgart · Kiste 1", "250 g", "spool");
    # empty where it does not apply.
    old_value: Mapped[str | None] = mapped_column(String(200), nullable=True)
    new_value: Mapped[str | None] = mapped_column(String(200), nullable=True)
