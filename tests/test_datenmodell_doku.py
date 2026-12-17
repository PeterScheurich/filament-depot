"""O-75: every table of the database is named in docs/datenmodell.md, so
the document cannot silently fall behind the code again (it lacked ten
tables before)."""

from __future__ import annotations

from pathlib import Path

DOKU = (Path(__file__).resolve().parent.parent / "docs" / "datenmodell.md").read_text(encoding="utf-8")


def test_jede_tabelle_steht_im_datenmodell():
    import app.models  # noqa: F401 - registers the tables
    import app.models.color_scheme  # noqa: F401
    import app.models.inventur  # noqa: F401
    import app.models.mailbox  # noqa: F401
    import app.models.settings  # noqa: F401
    import app.models.user  # noqa: F401
    from app.core.db import Base

    tabellen = set(Base.metadata.tables)
    assert len(tabellen) >= 27  # guards the import itself
    fehlen = sorted(name for name in tabellen if f"`{name}`" not in DOKU)
    assert not fehlen, f"not described in docs/datenmodell.md: {fehlen}"
