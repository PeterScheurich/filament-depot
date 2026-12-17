"""Storage (storage) within a location - O-35, E-142/E-143."""

from __future__ import annotations

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Storage(Base):
    """A storage (e.g. a box) within exactly one location.

    `is_default` marks the default storage of its location (E-142) - at
    most one per location, enforced by the application logic, not by a
    DB constraint (SQLite has no conditional unique index without
    further ado).
    """

    __tablename__ = "storage"

    id: Mapped[int] = mapped_column(primary_key=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("location.id"))
    name: Mapped[str] = mapped_column(String(100))
    is_default: Mapped[bool] = mapped_column(default=False)

    location: Mapped["Location"] = relationship()


class StorageMaterialDefault(Base):
    """Default storage for the rolls of one base material at one location
    (E-291) - e.g. "PLA goes into box A in Stuttgart". Optional: without
    an entry the default storage of the location applies. A variant
    ("PLA Silk+") follows its base material, so only base materials get
    an entry. Read through app/core/lager.py, never directly."""

    __tablename__ = "storage_material_default"
    __table_args__ = (UniqueConstraint("location_id", "material_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("location.id"))
    material_id: Mapped[int] = mapped_column(ForeignKey("material.id"))
    storage_id: Mapped[int] = mapped_column(ForeignKey("storage.id"))
