"""Spool type - empty weight of a spool, shared by several sorts (O-18).

Its own master data entity instead of a field per manufacturer or sort:
several sorts (also across manufacturers/materials) can reference the
same spool type, e.g. because a manufacturer uses the same spool for
PLA/PETG/ASA. Applies only to the supply type "Spule" (spool,
SupplyType.SPOOL), not to "Nachfüllung" (refill).
"""

from __future__ import annotations

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class SpoolType(Base):
    __tablename__ = "spool_type"

    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column(String(100), unique=True)
    empty_weight_g: Mapped[float] = mapped_column()
    outer_diameter_mm: Mapped[float | None] = mapped_column(nullable=True)
    height_mm: Mapped[float | None] = mapped_column(nullable=True)
    hole_diameter_mm: Mapped[float | None] = mapped_column(nullable=True)
    # "catalog" as long as empty_weight_g still equals the catalog
    # suggestion; cleared on manual editing (E-120/O-18, feedback from
    # Peter 2026-11-15: make the origin of imported values visible).
    empty_weight_source: Mapped[str | None] = mapped_column(String(20), nullable=True)
