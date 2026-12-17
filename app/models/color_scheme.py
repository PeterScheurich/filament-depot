"""Own colour scheme (layout round, part E; E-282)."""

from __future__ import annotations

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class ColorScheme(Base):
    """A colour scheme of one's own, for the whole installation: every
    device can choose it under "Theme" (the choice itself stays per
    device, like the other appearance settings, E-281).

    Only the three base colours are stored, as "#rrggbb". Everything else
    (secondary text, lines, field borders, button face, ...) is derived
    from them when a page is delivered - see app/core/farbschema.py - so
    a better derivation later improves every existing scheme as well.
    """

    __tablename__ = "color_scheme"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    bg_hex: Mapped[str] = mapped_column(String(7))
    text_hex: Mapped[str] = mapped_column(String(7))
    accent_hex: Mapped[str] = mapped_column(String(7))
