"""What happens when a different version of the app meets existing data (E-269).

An update is installed over the old program; the data folder stays. So
at start the app looks which version used the data last (a small file
next to the database):

- the same version: nothing to do;
- an older one (or none, with a database already there): the database
  is copied to `sicherungen/` first, then the app goes on and adds what
  the new version needs (app/core/migrationen.py);
- a newer one: the app does not start. An older program would not know
  what the newer one has stored and could damage it.
"""

from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from app.core.sprache import t

MERKER = "version.txt"
SICHERUNGEN = "sicherungen"


def _zahlen(version: str) -> tuple[int, ...]:
    """"0.9.10" -> (0, 9, 10), so 0.9.10 counts as newer than 0.9.9."""
    return tuple(int(teil) for teil in version.strip().split(".") if teil.isdigit())


def kopie_anlegen(database_path: Path, anlass: str) -> Path:
    """A copy of the database in `sicherungen/` next to it, named after
    the occasion - before a restore replaces all data (E-309). Made with
    SQLite's own backup, which is consistent while the app is running
    (unlike copying the file)."""
    ordner = database_path.parent / SICHERUNGEN
    ordner.mkdir(parents=True, exist_ok=True)
    stempel = datetime.now().strftime("%Y%m%d-%H%M%S")
    ziel = ordner / f"filament-vor-{anlass}-{stempel}.db"
    quelle = sqlite3.connect(database_path)
    try:
        kopie = sqlite3.connect(ziel)
        try:
            quelle.backup(kopie)
        finally:
            kopie.close()
    finally:
        quelle.close()
    return ziel


def versionswechsel_pruefen(data_dir: Path, database_path: Path, version: str) -> Path | None:
    """Call before anything touches the database. Returns the path of the
    backup copy if one was made, raises RuntimeError for data of a newer
    version."""
    merker = data_dir / MERKER
    bisher = merker.read_text(encoding="utf-8").strip() if merker.is_file() else ""
    if bisher == version:
        return None
    if bisher and _zahlen(bisher) > _zahlen(version):
        raise RuntimeError(t("fehler.daten_neuer", daten=bisher, programm=version))
    sicherung = None
    if database_path.is_file():
        ordner = data_dir / SICHERUNGEN
        ordner.mkdir(parents=True, exist_ok=True)
        stempel = datetime.now().strftime("%Y%m%d-%H%M%S")
        sicherung = ordner / f"filament-vor-{version}-{stempel}.db"
        shutil.copy2(database_path, sicherung)
    merker.write_text(version + "\n", encoding="utf-8")
    return sicherung
