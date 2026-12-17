"""How the database of an installation keeps up with the program (E-307).

Two kinds of work live here:

1. **Numbered steps** (`SCHRITTE`) change the *structure* of an existing
   database: new columns, renamed or removed columns, rebuilt tables.
   The database remembers how far it got as one number (SQLite's
   built-in `PRAGMA user_version`). At start, every step after that
   number runs, in order, each one completely or not at all. So any
   older installation reaches the newest structure in one go - however
   many versions it skips.
2. **Follow-up work** (`NACHARBEITEN`) fills in or repairs *values*. It
   runs at every start and after importing a backup (an older backup can
   lack values the current program expects), and must therefore be safe
   to run any number of times.

A new installation does not run any step: `create_all` builds the
newest structure directly, and the number is set to the last step.
`create_all` also runs before the steps on an existing database - a
table that is new in the models already exists (empty) when the steps
run.

**Rules for the numbered steps - they are what users' data depends on:**
- A step that was ever released is never changed, moved or removed.
  A correction is a new step at the end.
- Every change to a model that touches an existing table (new column,
  rename, removal, other type) needs a new step. The test
  `tests/test_migrationen.py` fails otherwise: it raises the database of
  every released version (`tests/daten/datenbank-*.sql`) and compares it
  with a freshly built one.
- With every release, add the structure of that version as
  `tests/daten/datenbank-<version>.sql` (see the test for how).
- Steps work on the plain SQLite connection with SQL. Renaming
  (`ALTER TABLE ... RENAME COLUMN`) and removing (`ALTER TABLE ... DROP
  COLUMN`) a column work directly; another type needs a new table, a
  copy and a rename.

**Checklist for a new NOT NULL column**, beyond its step:
1. One fixed value enough for all? -> `mapped_column(default=...)` and a
   DEFAULT in the step.
2. Value follows from another field? -> a function in NACHARBEITEN.
3. Needs a real human decision? -> a function in NACHARBEITEN that
   counts the affected rows instead of guessing, and tell Peter.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.core import verlauf
from app.core.sprache import t, tk, tn
from app.models.product import Product, ProductLink

# Columns added to existing tables before E-307, when the database did not
# know its own state yet. Step 1 adds every one that is missing - frozen,
# never extend this list: a new column gets a step of its own.
STAND_1_SPALTEN: dict[str, list[tuple[str, str]]] = {
    "product": [("description", "TEXT")],
    "filament_detail": [
        ("spool_type_id", "INTEGER"),
        ("extruder_temp_min_c", "REAL"),
        ("extruder_temp_max_c", "REAL"),
        ("bed_temp_min_c", "REAL"),
        ("bed_temp_max_c", "REAL"),
        ("print_speed_min_mms", "REAL"),
        ("print_speed_max_mms", "REAL"),
        # Default directly in the column, not as a separate backfill step:
        # existing rows should immediately have a valid JSON object, not
        # NULL (otherwise every place that reads it would have to handle
        # that separately).
        ("druckparameter_quelle", "TEXT DEFAULT '{}'"),
    ],
    "spool_type": [("empty_weight_source", "VARCHAR(20)")],
    "material": [("color_hex", "VARCHAR(7)")],
    # Storage skeleton (O-35/E-142/E-143): default 0 (off) or NULL, an
    # installation that is already running stays without the storage
    # function until it is switched on actively per location.
    "location": [("storage_enabled", "BOOLEAN DEFAULT 0")],
    "item": [("storage_id", "INTEGER")],
    # Default 1 (on) directly in the column: an installation that is
    # already running should not be cut off from the catalog unnoticed
    # (the previous behavior without this switch was "always on").
    "app_settings": [
        ("katalog_aktiv", "BOOLEAN DEFAULT 1"),
        # Default 0 (off): an installation that is already running should
        # not suddenly demand a login (E-111, the previous behavior was
        # "always without login").
        ("login_aktiv", "BOOLEAN DEFAULT 0"),
        ("qr_tag_ohne_anmeldung", "BOOLEAN DEFAULT 0"),
        # Default 0 (off): like login_aktiv without effect as long as
        # nobody enters mailbox credentials (O-59).
        ("mail_posteingang_aktiv", "BOOLEAN DEFAULT 0"),
    ],
    # The time range moves from the mailbox to the rule (E-191, structure
    # rebuild, Peter 2026-11-27) - the old column mailbox.zeitraum_tage is
    # left untouched (no DROP COLUMN in this mechanism). There it is NOT
    # NULL without a default value and therefore stays declared on the
    # model with a harmless value (app/models/mailbox.py, E-245).
    # connectors is new (E-198): the connector choice moves from the rule
    # definition to "Regel ausführen" (run rule). Default '[]' - an
    # already existing rule initially has no chosen target connector any
    # more, until one is ticked on the run page.
    "mail_regel": [("zeitraum_tage", "INTEGER DEFAULT 7"), ("connectors", "JSON DEFAULT '[]'")],
    # Mail date for the review (E-197, Peter 2026-11-27); connectors (E-198)
    # as with mail_regel.
    "mail_fund": [("datum", "DATETIME"), ("connectors", "JSON DEFAULT '[]'")],
    # Inventory check of one storage (E-279); NULL = the whole location,
    # as every check before.
    "inventory_check": [("storage_id", "INTEGER")],
}


def _stand_1_spalten(verbindung: sqlite3.Connection) -> None:
    """Step 1: everything up to version 0.9.0 - the columns that came
    after the first start of an installation. Checks each one, because
    installations from before E-307 have some or all of them already."""
    for tabelle, spalten in STAND_1_SPALTEN.items():
        if not verbindung.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (tabelle,)
        ).fetchone():
            continue
        vorhandene = {zeile[1] for zeile in verbindung.execute(f"PRAGMA table_info({tabelle})")}
        for name, typ in spalten:
            if name not in vorhandene:
                verbindung.execute(f"ALTER TABLE {tabelle} ADD COLUMN {name} {typ}")


# The numbered steps: step n is SCHRITTE[n - 1]. Only ever append (see
# the rules at the top).
SCHRITTE: list[Callable[[sqlite3.Connection], None]] = [
    _stand_1_spalten,
]
STAND = len(SCHRITTE)


def ist_leer(engine: Engine) -> bool:
    """True for a database without any table yet - a new installation.
    Ask before create_all, which fills it."""
    with engine.connect() as verbindung:
        return verbindung.exec_driver_sql(
            "SELECT 1 FROM sqlite_master WHERE type='table' LIMIT 1"
        ).first() is None


def stand_lesen(engine: Engine) -> int:
    """The number of the last step this database has been through."""
    with engine.connect() as verbindung:
        return verbindung.exec_driver_sql("PRAGMA user_version").scalar_one()


def schritte_ausfuehren(engine: Engine, neu: bool) -> list[int]:
    """At start, after create_all. A new installation is already at the
    newest structure and only gets the number. Otherwise every step after
    the stored number runs, each in a transaction of its own together
    with raising the number - a failing step leaves the database as it
    was before that step, and the next start tries again. Returns the
    numbers of the steps that ran."""
    with engine.connect() as sa_verbindung:
        verbindung = sa_verbindung.connection.driver_connection
        # Plain sqlite3 opens transactions only before INSERT/UPDATE/
        # DELETE on its own; ALTER TABLE would commit at once. So control
        # them explicitly here.
        bisher = verbindung.isolation_level
        verbindung.isolation_level = None
        try:
            if neu:
                verbindung.execute(f"PRAGMA user_version = {STAND}")
                return []
            stand = verbindung.execute("PRAGMA user_version").fetchone()[0]
            gelaufen = []
            for nummer in range(stand + 1, STAND + 1):
                verbindung.execute("BEGIN")
                try:
                    SCHRITTE[nummer - 1](verbindung)
                    verbindung.execute(f"PRAGMA user_version = {nummer}")
                    verbindung.execute("COMMIT")
                except BaseException:
                    verbindung.execute("ROLLBACK")
                    raise
                gelaufen.append(nummer)
            return gelaufen
        finally:
            verbindung.isolation_level = bisher


def _link_in_produktlinks_uebernehmen(session: Session) -> int:
    """Carry the old single field `product.link` (E-91) over into the new
    table `product_link` (O-32). The column itself is left untouched in
    the database (no DROP COLUMN in this mechanism) - it still exists on
    an installation that is already running, and was never created on a
    fresh one, because the model no longer knows it."""
    verbindung = session.connection()
    vorhandene_spalten = {
        zeile[1] for zeile in verbindung.exec_driver_sql("PRAGMA table_info(product)")
    }
    if "link" not in vorhandene_spalten:
        return 0
    zeilen = verbindung.exec_driver_sql(
        "SELECT id, link FROM product WHERE link IS NOT NULL AND link != ''"
    ).fetchall()
    anzahl = 0
    for product_id, link in zeilen:
        schon_uebernommen = session.execute(
            select(ProductLink.id).where(
                ProductLink.product_id == product_id, ProductLink.url == link
            )
        ).first()
        if schon_uebernommen is not None:
            continue
        session.add(ProductLink(product_id=product_id, label="", url=link))
        anzahl += 1
    return anzahl


def _verwaiste_links_entfernen(session: Session) -> int:
    """Remove links whose sort no longer exists - left behind by deleting
    a sort before O-74, point 5 was fixed. Safe to run several times."""
    verwaist = session.execute(
        select(ProductLink).where(~ProductLink.product_id.in_(select(Product.id)))
    ).scalars().all()
    for link in verwaist:
        session.delete(link)
    return len(verwaist)


NACHARBEITEN: list[tuple[str, Callable[[Session], int]]] = [
    (tk("migration.sorten_link"), _link_in_produktlinks_uebernehmen),
    (tk("migration.verwaiste_links"), _verwaiste_links_entfernen),
    (tk("migration.verlauf_nachgetragen"), verlauf.bestehende_rollen_nachtragen),
]


def nacharbeiten_ausfuehren(session: Session) -> list[str]:
    """For on_startup() and after an import: run all follow-up work and
    return the messages (empty list if there was nothing to do)."""
    meldungen = []
    for beschreibung, schritt in NACHARBEITEN:
        anzahl = schritt(session)
        if anzahl:
            meldungen.append(tn("migration.zeilen", anzahl, was=t(beschreibung)))
    if meldungen:
        session.commit()
    return meldungen
