"""Staging for connectors of the "stock update kind" (O-28).

Shared table for every source that reports something at one point in
time (e.g. an order mail) instead of staying retrievable live
permanently (unlike the catalog kind, E-65, deliberately without its
own table). Every connector writes here in this common format; `payload`
holds the connector-specific raw data (free-form, since every source
supplies different fields - only status/assignment are common).
"""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import JSON, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class StagingStatus(str, enum.Enum):
    NEW = "new"
    ASSIGNED = "assigned"
    DONE = "done"
    DISCARDED = "discarded"


class StagingEntry(Base):
    """An item line recognized by the connector, until Peter accepts or
    discards it (review step, O-28)."""

    __tablename__ = "staging_entry"
    __table_args__ = (UniqueConstraint("connector", "source_ref"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    connector: Mapped[str] = mapped_column(String(50))
    source_ref: Mapped[str] = mapped_column(String(300))
    raw_label: Mapped[str] = mapped_column(String(300))
    payload: Mapped[dict] = mapped_column(JSON)
    status: Mapped[StagingStatus] = mapped_column(Enum(StagingStatus), default=StagingStatus.NEW)
    assigned_product_id: Mapped[int | None] = mapped_column(
        ForeignKey("product.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    assigned_product: Mapped["Product | None"] = relationship()
