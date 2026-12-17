"""Material - its own master data (E-57), e.g. PLA, PETG, ABS.

Manufacturer-specific variants (e.g. "PLA Silk+") are their own
material entries, which point to their base material via
`base_material_id` (E-62) - no second field "base material"/"extension"
needed, the name of the variant is simply in its own `name`.
"""

from __future__ import annotations

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Material(Base):
    __tablename__ = "material"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    base_material_id: Mapped[int | None] = mapped_column(
        ForeignKey("material.id"), nullable=True
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # Identification color for a physical clip on the storage (E-187) - not
    # a real filament color, only useful for base materials (if it becomes
    # a variant, the color is dropped again, see app/main.py
    # material_bearbeiten()).
    color_hex: Mapped[str | None] = mapped_column(String(7), nullable=True)

    base_material: Mapped["Material | None"] = relationship(
        remote_side=[id], back_populates="variants"
    )
    variants: Mapped[list["Material"]] = relationship(back_populates="base_material")

    @property
    def is_base(self) -> bool:
        return self.base_material_id is None
