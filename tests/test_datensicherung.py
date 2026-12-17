"""Backup with the setup of the installation (O-77): settings, modules,
accounts and API access come along, the password of a mailbox does not;
a backup of a newer format is refused as a whole."""

from __future__ import annotations

import json

from seiten import ADMIN, HTML, anmelden, anmeldung_einrichten, beispieldaten
from test_api import bestand, token_anlegen

KENNWORT = "kein-echtes-kennwort"  # the mailbox password of beispieldaten


def _einspielen(client, sicherung: bytes):
    return client.post("/einstellungen/import", files={"datei": ("sicherung.json", sicherung, "application/json")})


def test_einrichtung_kommt_mit_postfach_kennwort_nicht(neue_installation):
    quelle = neue_installation()
    beispieldaten(quelle)  # all modules on, one mailbox with a rule
    anmeldung_einrichten(quelle)  # login on, logged in as admin
    token, _ = token_anlegen(quelle, "Werkstatt-Tablet")
    sicherung = quelle.get("/einstellungen/export").content
    inhalt = json.loads(sicherung)
    assert inhalt["version"] == 2
    assert {"app_settings", "modul_status", "users", "api_tokens", "mailboxes", "mail_regeln",
            "inventory_checks", "inventory_finds"} <= inhalt.keys()
    # The one readable secret is not in the file, hashes are.
    assert KENNWORT not in sicherung.decode("utf-8")
    assert [p["kennwort"] for p in inhalt["mailboxes"]] == [""]
    assert token not in sicherung.decode("utf-8") and ADMIN[1] not in sicherung.decode("utf-8")
    # Running sessions do not come along.
    assert "user_sessions" not in inhalt

    ziel = neue_installation()  # from here on `quelle` must not be used any more
    antwort = _einspielen(ziel, sicherung)
    assert antwort.status_code == 303 and "erfolg=" in antwort.headers["location"], antwort.headers["location"]
    assert "&postfaecher=1" in antwort.headers["location"]
    # Login came along: the page needs an account now - the one from the backup.
    assert ziel.get("/einstellungen/datensicherung", headers=HTML).status_code == 303
    anmelden(ziel, ADMIN)
    seite = ziel.get(antwort.headers["location"], headers=HTML).text
    assert "1 Postfächer kamen ohne Kennwort mit" in seite and 'href="/einstellungen/posteingang"' in seite
    # The API token works on as before.
    assert bestand(ziel, token).status_code == 200
    # Mailbox and rule are there, the password is empty.
    seite = ziel.get("/einstellungen/posteingang", headers=HTML).text
    assert "Testpostfach" in seite and "Bestellungen" in ziel.get("/einstellungen/posteingang/regeln", headers=HTML).text
    from app.core.db import SessionLocal
    from app.models.mailbox import Mailbox
    with SessionLocal() as session:
        assert [p.kennwort for p in session.query(Mailbox).all()] == [""]
    # Without an import nothing is said.
    assert "ohne Kennwort" not in ziel.get("/einstellungen/datensicherung?postfaecher=1", headers=HTML).text


def test_sicherung_einer_neueren_version_wird_abgelehnt(neue_installation):
    client = neue_installation()
    for inhalt, meldung in [
        ({"version": 99, "items": []}, "neueren Version der App (Format 99)"),
        ({"items": []}, "konnte nicht gelesen werden"),
        ([1, 2], "konnte nicht gelesen werden"),
    ]:
        antwort = _einspielen(client, json.dumps(inhalt).encode())
        assert antwort.status_code == 303 and "fehler=" in antwort.headers["location"]
        assert meldung in client.get(antwort.headers["location"], headers=HTML).text
    # Nothing was read in: the database is still empty and takes a backup.
    antwort = _einspielen(client, json.dumps({"version": 1, "locations": [{"id": 1, "name": "Werkstatt"}]}).encode())
    assert "erfolg=" in antwort.headers["location"], antwort.headers["location"]


def test_alte_sicherung_ohne_einrichtung_laesst_die_einrichtung_stehen(neue_installation):
    """A backup of format 1 has no setup: the module switches of the new
    installation stay as they are."""
    quelle = neue_installation()
    beispieldaten(quelle)
    inhalt = json.loads(quelle.get("/einstellungen/export").content)
    alt = {name: inhalt[name] for name in ("version", "locations", "products", "items")} | {"version": 1}
    ziel = neue_installation()
    vorher = ziel.get("/einstellungen/module", headers=HTML).text
    assert "erfolg=" in _einspielen(ziel, json.dumps(alt).encode()).headers["location"]
    assert ziel.get("/einstellungen/module", headers=HTML).text == vorher


def _wiederherstellen(client, sicherung: bytes):
    return client.post(
        "/einstellungen/wiederherstellen", files={"datei": ("sicherung.json", sicherung, "application/json")}
    )


def test_wiederherstellen_ersetzt_die_daten_mit_kopie_vorher(neue_installation):
    """Restore (E-309): with data present the page offers "Wiederherstellen"
    instead of reading in; it replaces everything with the backup, keeps a
    copy of the data before, and a file it cannot read changes nothing."""
    import os
    from pathlib import Path

    client = neue_installation()
    beispieldaten(client)
    sicherungen = Path(os.environ["FILAMENT_DATA_DIR"]) / "sicherungen"
    seite = client.get("/einstellungen/datensicherung", headers=HTML).text
    assert 'action="/einstellungen/wiederherstellen"' in seite and 'action="/einstellungen/import"' not in seite
    assert "data-rueckfrage=" in seite.split('action="/einstellungen/wiederherstellen"')[1].split(">")[0]

    sicherung = client.get("/einstellungen/export").content
    client.post("/standorte", data={"name": "Nach der Sicherung"})
    client.post("/rollen/3/verbraucht")
    assert "Nach der Sicherung" in client.get("/standorte", headers=HTML).text

    # A file that is no backup: refused, nothing changed, no copy made.
    antwort = _wiederherstellen(client, b"kein json")
    assert "fehler=" in antwort.headers["location"]
    assert "Nach der Sicherung" in client.get("/standorte", headers=HTML).text
    assert not sicherungen.exists() or not list(sicherungen.glob("filament-vor-wiederherstellen-*.db"))

    antwort = _wiederherstellen(client, sicherung)
    assert antwort.status_code == 303 and "erfolg=" in antwort.headers["location"], antwort.headers["location"]
    assert "filament-vor-wiederherstellen-" in antwort.headers["location"]
    assert "Nach der Sicherung" not in client.get("/standorte", headers=HTML).text
    assert "verbraucht" not in client.get("/rollen/3", headers=HTML).text.split("<h1")[1][:400].lower()
    assert len(list(sicherungen.glob("filament-vor-wiederherstellen-*.db"))) == 1
    # The tag of roll 3 is assigned again, as in the backup.
    assert client.get("/tags/finden", params={"tag_id": "testtag01"}).json()["pfad"] == "/rollen/3"
    # The mailbox was here already: it keeps its password (not in the file).
    assert "postfaecher=" not in antwort.headers["location"]
