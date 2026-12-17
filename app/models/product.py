"""Product group, sort and minimum stock (product_group/product/stock_setting).

Generic core shared by every product group (E-37); filament-specific
fields live in FilamentDetail, not on Product itself.
"""

from __future__ import annotations

from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.manufacturer import Manufacturer
from app.models.material import Material
from app.models.spool_type import SpoolType


class ProductGroup(Base):
    """Product group, e.g. filament (first and only group, E-37)."""

    __tablename__ = "product_group"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(100))


class Product(Base):
    """Sort - shared across product groups (A-03, A-60)."""

    __tablename__ = "product"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_group_id: Mapped[int] = mapped_column(ForeignKey("product_group.id"))
    manufacturer_id: Mapped[int] = mapped_column(ForeignKey("manufacturer.id"))
    name: Mapped[str] = mapped_column(String(200))
    color_name: Mapped[str] = mapped_column(String(100))
    color_hex: Mapped[str | None] = mapped_column(String(7), nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    catalog_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    product_group: Mapped[ProductGroup] = relationship()
    manufacturer: Mapped[Manufacturer] = relationship()
    filament_detail: Mapped["FilamentDetail | None"] = relationship(
        back_populates="product", uselist=False
    )

    @property
    def anzeigename(self) -> str:
        """How a sort is named everywhere it stands alone: "Bambu Lab PLA
        Basic, Schwarz" - one place for it instead of a copy on every page
        (O-92)."""
        return f"{self.manufacturer.name} {self.name}, {self.color_name}"


class ProductLink(Base):
    """Additional link to a sort, e.g. for different suppliers (O-32) -
    replaces the former single field `product.link` (E-91)."""

    __tablename__ = "product_link"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"))
    label: Mapped[str] = mapped_column(String(100), default="")
    url: Mapped[str] = mapped_column(String(500))

    product: Mapped[Product] = relationship()


class FilamentDetail(Base):
    """Filament-specific fields, 1:1 to Product of the filament group."""

    __tablename__ = "filament_detail"

    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), primary_key=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("material.id"))
    diameter_mm: Mapped[float] = mapped_column(default=1.75)
    net_weight_g: Mapped[int] = mapped_column(default=1000)
    spool_type_id: Mapped[int | None] = mapped_column(ForeignKey("spool_type.id"), nullable=True)

    # Print parameters (E-120, feedback from Peter 2026-11-15): optional
    # reference values, each as a range, since data sheets usually give
    # them that way. Print speed stays purely manual for now, because
    # SpoolmanDB provides no field for it.
    extruder_temp_min_c: Mapped[float | None] = mapped_column(nullable=True)
    extruder_temp_max_c: Mapped[float | None] = mapped_column(nullable=True)
    bed_temp_min_c: Mapped[float | None] = mapped_column(nullable=True)
    bed_temp_max_c: Mapped[float | None] = mapped_column(nullable=True)
    print_speed_min_mms: Mapped[float | None] = mapped_column(nullable=True)
    print_speed_max_mms: Mapped[float | None] = mapped_column(nullable=True)
    # For each field name (e.g. "extruder_temp_min_c") "catalog" as long as
    # the value still equals the catalog suggestion; the key disappears
    # as soon as someone changes the value by hand (make the origin
    # visible per single field, not only per sort - feedback from Peter).
    druckparameter_quelle: Mapped[dict] = mapped_column(JSON, default=dict)

    product: Mapped[Product] = relationship(back_populates="filament_detail")
    material: Mapped["Material"] = relationship()
    spool_type: Mapped["SpoolType | None"] = relationship()


class StockSetting(Base):
    """Minimum stock/reorder quantity per sort + location (A-40/A-41)."""

    __tablename__ = "stock_setting"
    __table_args__ = (UniqueConstraint("product_id", "location_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"))
    location_id: Mapped[int] = mapped_column(ForeignKey("location.id"))
    minimum_stock: Mapped[int] = mapped_column(default=0)
    reorder_quantity: Mapped[int] = mapped_column(default=0)

    product: Mapped[Product] = relationship()
    location: Mapped["Location"] = relationship()
