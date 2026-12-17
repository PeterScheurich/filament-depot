"""Inventory check of one location (A-72 to A-74, E-275), or of one
storage of it (E-279).

One row per inventory check, and one row per roll found during it. While
`finished_at` is empty the check is running - at most one at a time. When
it is finished, only the two numbers stay of interest ("checked on
01.12., 20 of 21 found"); the finds are kept with it.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class InventoryCheck(Base):
    __tablename__ = "inventory_check"

    id: Mapped[int] = mapped_column(primary_key=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("location.id"))
    # Set: only the rolls of this storage are checked (E-279); empty: the
    # whole location.
    storage_id: Mapped[int | None] = mapped_column(ForeignKey("storage.id"), nullable=True)
    started_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(nullable=True)
    # Written when the check is finished: rolls booked at the location,
    # and how many of them were found.
    expected_count: Mapped[int | None] = mapped_column(nullable=True)
    found_count: Mapped[int | None] = mapped_column(nullable=True)

    location: Mapped["Location"] = relationship()
    storage: Mapped["Storage | None"] = relationship()

    @property
    def ort(self) -> str:
        """What is checked, for headings: "Werkstatt" or "Werkstatt · Regal 1"."""
        return f"{self.location.name} · {self.storage.name}" if self.storage else self.location.name


class InventoryFind(Base):
    """A roll seen during a check - by opening its page or by hand."""

    __tablename__ = "inventory_find"

    id: Mapped[int] = mapped_column(primary_key=True)
    check_id: Mapped[int] = mapped_column(ForeignKey("inventory_check.id"))
    item_id: Mapped[int] = mapped_column(ForeignKey("item.id"))
    found_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    item: Mapped["Item"] = relationship()
