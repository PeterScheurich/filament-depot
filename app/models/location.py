"""Location (location) - A-30/A-31."""

from __future__ import annotations

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Location(Base):
    __tablename__ = "location"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)

    # The storage function can be switched on/off per location
    # (O-35/E-142) - unlike the global module switches (E-36), because it
    # can make sense at one location and not at another.
    storage_enabled: Mapped[bool] = mapped_column(default=False)
