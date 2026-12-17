"""Full data export/import as JSON, independent of the exact table
schema.

Backup = copying the file (E-28) is only enough as long as the schema
does not change. In the alpha phase it changes all the time (feedback
from Peter, 2026-11-14: "What happens if the data model is changed in
the meantime?") - an SQLite file-copy backup from an older schema
version then no longer fits the current code. This export/import reads
and writes generically through the ORM columns of every model (not
maintained field by field by hand), so that a new column is exported
automatically instead of being forgotten.

Import deliberately only goes into an empty database: IDs are taken over
one to one, mixing with existing rows would risk collisions or wrong
assignments.

A backup can come from an older schema version and lack required fields
that did not exist back then - see app/core/migrationen.py, which the
import route calls afterwards.

Since format 2 (O-77) the backup also carries the setup of the
installation: settings, module switches, accounts and API access (their
passwords and tokens only as hashes), mailboxes and mail rules. The
password of a mailbox is left out on purpose - it is the one secret that
would stand readable in the file; after an import it is entered once
more. Running sessions and mails found but not processed are not part of
it.
"""

from __future__ import annotations

import enum
from datetime import datetime
from typing import Any

from sqlalchemy import Enum as SAEnum
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.orm import Session

from app.models import (
    FilamentDetail,
    Item,
    ItemEvent,
    Location,
    Manufacturer,
    Material,
    Product,
    ProductGroup,
    ProductLink,
    SpoolType,
    StagingEntry,
    StockSetting,
    Storage,
    StorageMaterialDefault,
    Tag,
    TagAssignment,
)
from app.models.color_scheme import ColorScheme
from app.models.inventur import InventoryCheck, InventoryFind
from app.models.mailbox import MailFund, Mailbox, MailRegel
from app.models.settings import AppSettings, ModulStatus
from app.models.user import ApiToken, User, UserSession

# Order = dependencies first (only for readability during import;
# SQLite does not actively check foreign keys in this app).
EXPORT_TABELLEN: list[tuple[str, type]] = [
    ("product_groups", ProductGroup),
    ("locations", Location),
    # Storage (Lager, E-144) must be part of the backup: items carry a
    # storage_id, which would otherwise point to nothing after an import.
    ("storages", Storage),
    ("manufacturers", Manufacturer),
    ("materials", Material),
    # Default storage per base material (E-291), after storages and materials.
    ("storage_material_defaults", StorageMaterialDefault),
    ("spool_types", SpoolType),
    ("products", Product),
    ("filament_details", FilamentDetail),
    ("product_links", ProductLink),
    ("items", Item),
    # History of the rolls (E-285).
    ("item_events", ItemEvent),
    ("stock_settings", StockSetting),
    ("tags", Tag),
    ("tag_assignments", TagAssignment),
    ("staging_entries", StagingEntry),
    # Own colour schemes (E-282) are data of the installation as well.
    ("color_schemes", ColorScheme),
    # Inventory checks with what was found (E-275), after items.
    ("inventory_checks", InventoryCheck),
    ("inventory_finds", InventoryFind),
]

# The setup of the installation (O-77). A fresh installation creates
# settings and module switches itself at its first start, so these tables
# are never empty: an import replaces them as a whole instead of requiring
# them to be empty.
EINRICHTUNG_TABELLEN: list[tuple[str, type]] = [
    ("app_settings", AppSettings),
    ("modul_status", ModulStatus),
    ("users", User),
    ("api_tokens", ApiToken),
    ("mailboxes", Mailbox),
    ("mail_regeln", MailRegel),
]

# What never goes into the file: the mailbox password (stored readable,
# as the mail server needs it) - replaced by an empty value.
NICHT_IN_DIE_DATEI: dict[type, dict[str, Any]] = {Mailbox: {"kennwort": ""}}

# 1: stock data only. 2: with the setup of the installation (O-77).
EXPORT_VERSION = 2


class NeuereSicherung(ValueError):
    """The backup comes from a newer version of the app than this one."""

    def __init__(self, version: int) -> None:
        super().__init__(version)
        self.version = version


def _wert_zu_json(wert: Any) -> Any:
    if isinstance(wert, datetime):
        return wert.isoformat()
    if isinstance(wert, enum.Enum):
        return wert.value
    return wert


def _zeile_zu_dict(zeile: object) -> dict[str, Any]:
    mapper = sa_inspect(zeile).mapper
    return {spalte.key: _wert_zu_json(getattr(zeile, spalte.key)) for spalte in mapper.columns}


def _json_zu_wert(spalte: Any, wert: Any) -> Any:
    if wert is None:
        return None
    if isinstance(spalte.type, SAEnum) and spalte.type.enum_class is not None:
        return spalte.type.enum_class(wert)
    if spalte.type.python_type is datetime:
        return datetime.fromisoformat(wert)
    return wert


def _dict_zu_zeile(modell: type, daten: dict[str, Any]) -> object:
    mapper = sa_inspect(modell)
    zeile = modell()
    for spalte in mapper.columns:
        if spalte.key in daten:
            setattr(zeile, spalte.key, _json_zu_wert(spalte, daten[spalte.key]))
    return zeile


def daten_exportieren(session: Session) -> dict[str, Any]:
    ergebnis: dict[str, Any] = {
        "version": EXPORT_VERSION,
        "exportiert_am": datetime.utcnow().isoformat(),
    }
    for name, modell in EXPORT_TABELLEN + EINRICHTUNG_TABELLEN:
        weglassen = NICHT_IN_DIE_DATEI.get(modell, {})
        ergebnis[name] = [
            {**_zeile_zu_dict(zeile), **weglassen} for zeile in session.query(modell).all()
        ]
    return ergebnis


def datenbank_ist_leer(session: Session) -> bool:
    """True if none of the export tables contains rows yet.

    The product group table is skipped on purpose: the application creates
    the "filament" group itself at every start (app/main.py,
    _ensure_filament_group), so a freshly installed database is never
    literally empty there. Counting it made every import fail with
    "already contains data" (review 2026-11-27, E-205)."""
    for _, modell in EXPORT_TABELLEN:
        if modell is ProductGroup:
            continue
        if session.query(modell).first() is not None:
            return False
    return True


def _einrichtung_leeren(session: Session) -> None:
    """Removes the setup this installation has so far, before the one of
    the backup takes its place. Sessions go as well: they belonged to the
    accounts so far, and the same number could now mean another account.
    Mails found but not processed hang on the rules being replaced."""
    for modell in (MailFund, MailRegel, Mailbox, UserSession, ApiToken, User, ModulStatus, AppSettings):
        session.query(modell).delete()
    session.flush()


def sicherung_pruefen(inhalt: Any) -> None:
    """Is this a backup this version can read? Raises NeuereSicherung for
    a backup of a newer format and ValueError for anything without a
    readable format number. Checked before anything is changed - a
    restore (E-309) must not empty the data for a file it cannot read."""
    if not isinstance(inhalt, dict):
        raise ValueError  # not a backup: the route says so in its own words
    version = inhalt.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ValueError  # no readable format number
    if version > EXPORT_VERSION:
        raise NeuereSicherung(version)


def daten_leeren(session: Session) -> None:
    """Removes the stock data, so that a backup can take its place
    (restore, E-309). Without commit: together with daten_importieren it
    is one transaction, and a failing import brings everything back.
    The product group stays - daten_importieren replaces it when the
    backup brings its own. The setup is replaced by daten_importieren
    itself (_einrichtung_leeren)."""
    for _, modell in reversed(EXPORT_TABELLEN):
        if modell is not ProductGroup:
            session.query(modell).delete()
    session.flush()


def daten_importieren(session: Session, inhalt: dict[str, Any]) -> int:
    """Inserts the exported rows in the order of EXPORT_TABELLEN, then the
    setup (EINRICHTUNG_TABELLEN) in place of the one there was.
    Returns the number of inserted rows. Requires the database to be
    empty (check with datenbank_ist_leer first, or daten_leeren). Raises
    what sicherung_pruefen raises."""
    sicherung_pruefen(inhalt)
    anzahl = 0
    # The automatically created product group (see datenbank_ist_leer) would
    # collide with the imported one, which keeps its original id. Replace it,
    # but only if the backup really brings its own groups along.
    if inhalt.get("product_groups"):
        session.query(ProductGroup).delete()
        session.flush()
    tabellen = list(EXPORT_TABELLEN)
    # A backup of format 1 has no setup: the one here stays.
    if any(name in inhalt for name, _ in EINRICHTUNG_TABELLEN):
        _einrichtung_leeren(session)
        tabellen += EINRICHTUNG_TABELLEN
    for name, modell in tabellen:
        for roh_zeile in inhalt.get(name, []):
            session.add(_dict_zu_zeile(modell, {**roh_zeile, **NICHT_IN_DIE_DATEI.get(modell, {})}))
            anzahl += 1
        session.flush()
    session.commit()
    return anzahl
