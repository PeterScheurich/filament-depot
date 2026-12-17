"""Roll/specimen (item) - A-06, A-10, E-19."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Status(str, enum.Enum):
    PACKED = "packed"
    IN_USE = "in_use"
    CONSUMED = "consumed"


class SupplyType(str, enum.Enum):
    SPOOL = "spool"
    REFILL = "refill"


class LabelStatus(str, enum.Enum):
    OPEN = "open"
    PRINTED = "printed"


class Item(Base):
    """A single, physically existing roll (A-06)."""

    __tablename__ = "item"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"))
    location_id: Mapped[int] = mapped_column(ForeignKey("location.id"))
    # Storage within the location (O-35/E-142), nullable: the storage
    # function is optional and can be switched off per location; the field
    # also counts as the "last known storage place" - it simply stays when
    # the roll changes to "in Nutzung" (in use), instead of having to be
    # maintained by force (E-143).
    storage_id: Mapped[int | None] = mapped_column(ForeignKey("storage.id"), nullable=True)

    status: Mapped[Status] = mapped_column(Enum(Status), default=Status.PACKED)
    supply_type: Mapped[SupplyType] = mapped_column(Enum(SupplyType))
    label_status: Mapped[LabelStatus] = mapped_column(
        Enum(LabelStatus), default=LabelStatus.OPEN
    )

    remaining_amount: Mapped[float | None] = mapped_column(nullable=True)
    remaining_unit: Mapped[str | None] = mapped_column(String(10), nullable=True)

    received_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    in_use_since: Mapped[datetime | None] = mapped_column(nullable=True)
    consumed_at: Mapped[datetime | None] = mapped_column(nullable=True)

    product: Mapped["Product"] = relationship()
    location: Mapped["Location"] = relationship()
    storage: Mapped["Storage | None"] = relationship()
