"""Updates over several versions (E-307): any released database reaches
the newest structure in one go.

tests/daten/datenbank-<version>.sql holds the structure of each released
version. Each one is built, raised with the numbered steps and compared
with a database that create_all builds freshly. A model change without
a step for it fails here.

**With every release**, add the file for it: build a fresh installation
of that version, then dump `SELECT sql FROM sqlite_master` - as the
existing file shows - together with its `PRAGMA user_version`.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pytest
from conftest import app_laden

DATEN = Path(__file__).parent / "daten"
VORLAGEN = sorted(DATEN.glob("datenbank-*.sql"))


def _art(typ: str) -> str:
    """The kind of column SQLite makes of a declared type (its "type
    affinity" rules): REAL and DOUBLE are the same, VARCHAR(7) and TEXT
    too. That is what matters for the data."""
    typ = typ.upper()
    if typ == "JSON":
        # SQLAlchemy keeps JSON as text in SQLite; installations from
        # before E-307 got the column druckparameter_quelle as TEXT.
        return "TEXT"
    if "INT" in typ:
        return "INTEGER"
    if any(teil in typ for teil in ("CHAR", "CLOB", "TEXT")):
        return "TEXT"
    if not typ or "BLOB" in typ:
        return "BLOB"
    if any(teil in typ for teil in ("REAL", "FLOA", "DOUB")):
        return "REAL"
    return "NUMERIC"


def _aufbau(pfad: Path) -> dict[str, dict[str, str]]:
    """Tables -> columns -> kind of column. The order of the columns is
    left out: a column added later always comes last."""
    verbindung = sqlite3.connect(pfad)
    try:
        tabellen = [z[0] for z in verbindung.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        return {
            tabelle: {z[1]: _art(z[2]) for z in verbindung.execute(f"PRAGMA table_info({tabelle})")}
            for tabelle in tabellen
        }
    finally:
        verbindung.close()


def _user_version(pfad: Path) -> int:
    verbindung = sqlite3.connect(pfad)
    try:
        return verbindung.execute("PRAGMA user_version").fetchone()[0]
    finally:
        verbindung.close()


@pytest.fixture
def frisch(tmp_path):
    """The app loaded against an empty data folder, plus the structure of
    a fresh database built the way a new installation builds it."""
    app_laden(tmp_path / "daten")
    from sqlalchemy import create_engine

    from app.core import migrationen
    from app.core.db import Base

    pfad = tmp_path / "frisch.db"
    engine = create_engine(f"sqlite:///{pfad}")
    neu = migrationen.ist_leer(engine)
    Base.metadata.create_all(engine)
    migrationen.schritte_ausfuehren(engine, neu)
    engine.dispose()
    return pfad


def _hochheben(sql: str, pfad: Path) -> list[int]:
    """Build a database from the dumped structure and raise it the way
    the start of the app does."""
    from sqlalchemy import create_engine

    from app.core import migrationen
    from app.core.db import Base

    verbindung = sqlite3.connect(pfad)
    verbindung.executescript(sql)
    verbindung.close()
    engine = create_engine(f"sqlite:///{pfad}")
    try:
        neu = migrationen.ist_leer(engine)
        assert not neu
        Base.metadata.create_all(engine)
        return migrationen.schritte_ausfuehren(engine, neu)
    finally:
        engine.dispose()


def test_es_gibt_eine_vorlage_je_veroeffentlichter_version():
    assert VORLAGEN, "tests/daten/datenbank-*.sql fehlt"


def test_neue_installation_steht_gleich_auf_dem_letzten_schritt(frisch):
    from app.core import migrationen

    assert _user_version(frisch) == migrationen.STAND


@pytest.mark.parametrize("vorlage", VORLAGEN, ids=lambda p: p.stem)
def test_jede_alte_version_kommt_in_einem_zug_auf_den_neuesten_stand(vorlage, frisch, tmp_path):
    from app.core import migrationen

    pfad = tmp_path / "alt.db"
    sql = vorlage.read_text(encoding="utf-8")
    gefunden = re.search(r"PRAGMA user_version = (\d+)", sql)
    stand = int(gefunden.group(1)) if gefunden else 0
    # exactly the steps that version lacks - none if it is up to date
    assert _hochheben(sql, pfad) == list(range(stand + 1, migrationen.STAND + 1))
    assert _user_version(pfad) == migrationen.STAND
    assert _aufbau(pfad) == _aufbau(frisch), (
        "Datenmodell geändert ohne nummerierten Schritt (app/core/migrationen.py)"
    )


def test_aeltere_installation_ohne_die_spaeteren_spalten(frisch, tmp_path):
    """An installation from long before 0.9.0 lacks columns that came
    later. Step 1 adds every one of them."""
    from app.core import migrationen

    sql = (DATEN / "datenbank-0.9.0.sql").read_text(encoding="utf-8")
    pfad = tmp_path / "uralt.db"
    verbindung = sqlite3.connect(pfad)
    verbindung.executescript(sql)
    entfernt = 0
    for tabelle, spalten in migrationen.STAND_1_SPALTEN.items():
        for name, _typ in spalten:
            try:
                verbindung.execute(f"ALTER TABLE {tabelle} DROP COLUMN {name}")
                entfernt += 1
            except sqlite3.OperationalError:
                pass  # part of a foreign key: SQLite cannot remove it
    verbindung.close()
    assert entfernt >= 10
    from sqlalchemy import create_engine

    from app.core.db import Base

    engine = create_engine(f"sqlite:///{pfad}")
    Base.metadata.create_all(engine)
    gelaufen = migrationen.schritte_ausfuehren(engine, False)
    engine.dispose()
    assert gelaufen == list(range(1, migrationen.STAND + 1))
    assert _aufbau(pfad) == _aufbau(frisch)


def test_ein_fehlschlagender_schritt_laesst_die_datenbank_wie_sie_war(frisch, tmp_path, monkeypatch):
    """Each step runs completely or not at all - and the number only
    moves with it."""
    from sqlalchemy import create_engine

    from app.core import migrationen

    def kaputt(verbindung):
        verbindung.execute("ALTER TABLE location ADD COLUMN probe INTEGER")
        raise RuntimeError("Schritt bricht ab")

    monkeypatch.setattr(migrationen, "SCHRITTE", [*migrationen.SCHRITTE, kaputt])
    monkeypatch.setattr(migrationen, "STAND", len(migrationen.SCHRITTE))
    engine = create_engine(f"sqlite:///{frisch}")
    with pytest.raises(RuntimeError):
        migrationen.schritte_ausfuehren(engine, False)
    engine.dispose()
    assert _user_version(frisch) == migrationen.STAND - 1
    assert "probe" not in _aufbau(frisch)["location"]


def test_schritte_werden_nur_angehaengt():
    """A released step is never changed or moved - at least the names
    and the order of the existing ones are pinned here."""
    from app.core import migrationen

    namen = [schritt.__name__ for schritt in migrationen.SCHRITTE]
    assert namen[:1] == ["_stand_1_spalten"]
    assert re.search(r"never extend this list", Path(migrationen.__file__).read_text(encoding="utf-8"))
