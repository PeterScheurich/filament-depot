"""The password of a mailbox (O-74 point 4): it never goes to the browser,
an empty field keeps it, and with login on only an admin sets mailboxes
up."""

from __future__ import annotations

from html import unescape

from seiten import HTML, NEUES_KONTO, anmelden, anmeldung_einrichten, beispieldaten
from test_absicherung import zweiter_browser

KENNWORT = "kein-echtes-kennwort"  # the mailbox password of beispieldaten
SEITE = "/einstellungen/posteingang/postfaecher/1"
FELDER = {
    "bezeichnung": "Testpostfach",
    "imap_host": "imap.invalid",
    "imap_port": "993",
    "benutzername": "niemand@example.invalid",
    "ordner": "INBOX",
    "aktiv": "on",
}


def _gespeichert() -> str:
    from app.core.db import SessionLocal
    from app.models.mailbox import Mailbox
    with SessionLocal() as session:
        return session.get(Mailbox, 1).kennwort


def test_kennwort_steht_nie_in_der_seite_und_leer_behaelt_es(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    seite = client.get(SEITE, headers=HTML).text
    assert KENNWORT not in seite and "Leer lassen, um das gespeicherte Kennwort zu behalten" in seite
    assert KENNWORT not in client.get("/einstellungen/posteingang", headers=HTML).text

    # Saving with an empty field keeps the password, other fields change.
    antwort = client.post(SEITE, data=FELDER | {"bezeichnung": "Umbenannt", "kennwort": ""})
    assert antwort.status_code == 303 and "fehler=" not in antwort.headers["location"]
    assert _gespeichert() == KENNWORT and "Umbenannt" in client.get(SEITE, headers=HTML).text
    # A new password replaces it.
    client.post(SEITE, data=FELDER | {"kennwort": "neues-kennwort"})
    assert _gespeichert() == "neues-kennwort"


def test_verbindungstest_nimmt_das_gespeicherte_kennwort(neue_installation, monkeypatch):
    client = neue_installation()
    beispieldaten(client)
    from app.modules.mail_posteingang import router

    benutzt = []
    monkeypatch.setattr(router, "verbindung_testen", lambda host, port, name, kennwort, ordner: benutzt.append(kennwort))
    daten = {k: FELDER[k] for k in ("imap_host", "imap_port", "benutzername", "ordner")}
    assert client.post("/einstellungen/posteingang/verbindungstest", data=daten | {"kennwort": "", "postfach_id": "1"}).json() == {"ok": True}
    assert client.post("/einstellungen/posteingang/verbindungstest", data=daten | {"kennwort": "getippt", "postfach_id": "1"}).json() == {"ok": True}
    assert benutzt == [KENNWORT, "getippt"]


def test_postfach_ohne_kennwort_verlangt_eins(neue_installation):
    """After importing a backup a mailbox has no password (E-301)."""
    client = neue_installation()
    beispieldaten(client)
    from app.core.db import SessionLocal
    from app.models.mailbox import Mailbox
    with SessionLocal() as session:
        session.get(Mailbox, 1).kennwort = ""
        session.commit()
    assert "Kennwort fehlt" in client.get("/einstellungen/posteingang", headers=HTML).text
    seite = unescape(client.get(SEITE, headers=HTML).text)
    assert 'name="kennwort" required' in seite and "Noch kein Kennwort gespeichert" in seite
    antwort = client.post(SEITE, data=FELDER | {"kennwort": ""})
    assert "fehler=" in antwort.headers["location"]
    assert "es ist noch keins gespeichert" in client.get(antwort.headers["location"], headers=HTML).text
    client.post(SEITE, data=FELDER | {"kennwort": "wieder-da"})
    assert _gespeichert() == "wieder-da"


def test_mit_anmeldung_richtet_nur_ein_admin_postfaecher_ein(neue_installation):
    admin = neue_installation()
    beispieldaten(admin)
    anmeldung_einrichten(admin)
    konto = zweiter_browser(admin)
    anmelden(konto, NEUES_KONTO)
    konto.post("/passwort-setzen", data={"neues_passwort": "eigenes-1", "passwort_wiederholen": "eigenes-1"})
    for adresse in ("/einstellungen/posteingang", SEITE):
        assert konto.get(adresse, headers=HTML).status_code == 403, adresse
        assert admin.get(adresse, headers=HTML).status_code == 200, adresse
    assert konto.post(SEITE, data=FELDER | {"kennwort": "fremd"}).status_code == 403
    assert konto.post("/einstellungen/posteingang/verbindungstest", data={"postfach_id": "1"}).status_code == 403
    assert konto.post(SEITE + "/loeschen").status_code == 403
    assert _gespeichert() == KENNWORT
    # Fetching and the rules stay open to the account.
    assert konto.get("/wareneingang/postfach", headers=HTML).status_code == 200
    assert konto.get("/einstellungen/posteingang/regeln", headers=HTML).status_code == 200
