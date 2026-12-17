"""Mail inbox module: mailboxes and rules are set up under the settings,
order mails are fetched on one page under "Wareneingang" (E-215, E-244).

No test opens a connection to the outside: fetching is tested with a
mailbox that is made up here.
"""

from __future__ import annotations

import re
from html import unescape
from urllib.parse import unquote_plus

import pytest

from seiten import HTML, beispieldaten

ABRUFEN = "/wareneingang/postfach"
REGELN = "/einstellungen/posteingang/regeln"
REGEL = {"mailbox_id": "1", "bezeichnung": "Versandmails", "betreff_enthaelt": "Versand",
         "zeitraum_tage": "14", "connectors": "bambu_bestellmail", "aktiv": "on"}


@pytest.fixture
def postfach(neue_installation, monkeypatch):
    """App with the example data; fetching returns the mails in `mails`
    instead of asking a mail server, and `abrufe` notes every search."""
    client = neue_installation()
    beispieldaten(client)  # mailbox 1 "Testpostfach" with rule 1 "Bestellungen", 30 days
    # Only now: every installation of the tests loads the app anew.
    import app.modules.mail_posteingang.router as router

    mails, abrufe = [], []

    def mails_abrufen(mailbox, zeitraum_tage):
        abrufe.append((mailbox.bezeichnung, zeitraum_tage))
        return list(mails)

    monkeypatch.setattr(router, "mails_abrufen", mails_abrufen)
    return client, mails, abrufe


def meldung(antwort, art="erfolg"):
    assert antwort.status_code == 303
    ziel = antwort.headers["location"]
    return ziel.split("?")[0], unquote_plus(ziel.split(f"{art}=")[1].split("&")[0]) if f"{art}=" in ziel else ""


def test_postfach_und_regel_anlegen_aendern_loeschen(neue_installation):
    client = neue_installation()
    beispieldaten(client)

    uebersicht = client.get("/einstellungen/posteingang", headers=HTML).text
    assert "Testpostfach" in uebersicht and "· 1 Regel<" in re.sub(r"\s+", " ", uebersicht).replace(" <", "<")

    # Period and target are part of the rule (E-244): shown in the list ...
    regeln = client.get(REGELN, headers=HTML).text
    assert "letzte 30 Tage" in regeln and "Ziel: Bambu-Lab-Bestellmail" in regeln
    # ... and a new rule starts with the only target there is.
    assert 'name="connectors" value="bambu_bestellmail"\n    checked' in regeln

    # change the rule
    antwort = client.post(f"{REGELN}/1/bearbeiten", data=REGEL)
    assert antwort.status_code == 303 and "fehler=" not in antwort.headers["location"]
    regeln = client.get(REGELN, headers=HTML).text
    # new name is shown, the sender criterion that was not sent again is gone
    assert "Versandmails" in regeln and "shop@example.invalid" not in regeln
    assert "letzte 14 Tage" in regeln
    formular = client.get(f"{REGELN}/1/bearbeiten", headers=HTML).text
    assert 'name="zeitraum_tage" value="14"' in formular

    # a rule without a target is refused with a message, when edited and when created
    ohne_ziel = {k: v for k, v in REGEL.items() if k != "connectors"}
    for adresse in (f"{REGELN}/1/bearbeiten", REGELN):
        seite, fehler = meldung(client.post(adresse, data=ohne_ziel), "fehler")
        assert fehler == "Bitte mindestens ein Ziel für die gefundenen Mails wählen.", adresse
    assert "letzte 14 Tage" in client.get(REGELN, headers=HTML).text  # unchanged

    # change the mailbox
    antwort = client.post(
        "/einstellungen/posteingang/postfaecher/1",
        data={
            "bezeichnung": "Umbenannt",
            "imap_host": "imap.invalid",
            "benutzername": "niemand@example.invalid",
            "kennwort": "kein-echtes-kennwort",
            "aktiv": "on",
        },
    )
    assert antwort.status_code in (200, 303)
    assert "Umbenannt" in client.get("/einstellungen/posteingang", headers=HTML).text

    # a rule without a name is refused with a message, not with an error page
    antwort = client.post(REGELN, data={"mailbox_id": "1", "bezeichnung": " "})
    assert antwort.status_code == 303

    # deleting the mailbox takes its rules along
    assert client.post("/einstellungen/posteingang/postfaecher/1/loeschen").status_code == 303
    assert "Umbenannt" not in client.get("/einstellungen/posteingang", headers=HTML).text
    assert "Versandmails" not in client.get(REGELN, headers=HTML).text
    assert client.get("/einstellungen/posteingang/postfaecher/1", headers=HTML).status_code == 404


def test_abrufen_auswaehlen_uebernehmen_auf_einer_seite(postfach):
    """The daily way (E-244): one button, the mails found below it on the
    same page, what is taken over leads to the open positions."""
    from seiten import BESTELLMAIL, BESTELLNUMMER

    client, mails, abrufe = postfach
    seite = client.get(ABRUFEN, headers=HTML).text
    assert "<h1>Bestellmails abrufen</h1>" in seite
    assert "Durchsucht 1 Postfach nach 1 Regel." in seite
    assert 'href="/wareneingang">← Wareneingang</a>' in seite
    # nothing of the rules is edited here any more
    assert "zeitraum_tage" not in seite and 'name="connectors"' not in seite and "<table" not in seite

    # nothing matches: stay, say so
    mails.append(("werbung@example.invalid", "Angebot", None, b"x"))
    ziel, text = meldung(client.post(f"{ABRUFEN}/abrufen"))
    assert ziel == ABRUFEN and text == "„Bestellungen“: 1 geprüft, 0 passend."
    assert abrufe == [("Testpostfach", 30)]  # the period of the rule
    assert "<table" not in client.get(ABRUFEN, headers=HTML).text

    # two match: they are listed on the same page, ticked
    neu = BESTELLMAIL.replace(BESTELLNUMMER.encode(), b"DE777777777777777777")
    mails += [("shop@example.invalid", "Versandt", None, neu), ("shop@example.invalid", "Rechnung", None, b"x")]
    ziel, text = meldung(client.post(f"{ABRUFEN}/abrufen"))
    assert ziel == ABRUFEN and text == "„Bestellungen“: 3 geprüft, 2 passend."
    seite = client.get(f"{ABRUFEN}?erfolg={text}", headers=HTML).text
    assert "2 Mails gefunden" in seite and "Versandt" in seite and "Rechnung" in seite and text in seite
    assert seite.count('type="checkbox" name="ausgewaehlt"') == 2 and 'action="/wareneingang/postfach/uebernehmen"' in seite
    # fetching again does not list a mail twice
    client.post(f"{ABRUFEN}/abrufen")
    assert client.get(ABRUFEN, headers=HTML).text.count('type="checkbox" name="ausgewaehlt"') == 2

    # take over the first only: on to the open positions, the other one is discarded
    erster = re.findall(r'name="ausgewaehlt" value="(\d+)"', client.get(ABRUFEN, headers=HTML).text)[0]
    ziel, text = meldung(client.post(f"{ABRUFEN}/uebernehmen", data={"ausgewaehlt": erster}))
    assert ziel == "/wareneingang/positionen" and text == "1 Mail eingelesen, 2 neue Positionen."
    assert "<table" not in client.get(ABRUFEN, headers=HTML).text

    # the old addresses are gone (E-242: no forwarding)
    assert client.get(f"{ABRUFEN}/funde", headers=HTML).status_code == 404
    assert client.post(f"{ABRUFEN}/alle").status_code in (404, 405)


def test_abrufen_fehler_und_regel_ohne_ziel(postfach, monkeypatch):
    import app.modules.mail_posteingang.router as router
    from app.core.db import SessionLocal
    from app.models import MailRegel

    client, mails, abrufe = postfach

    # A mailbox that cannot be reached: a message, not an error page.
    def nicht_erreichbar(mailbox, zeitraum_tage):
        raise router.AbrufFehler("Anmeldung fehlgeschlagen.")

    monkeypatch.setattr(router, "mails_abrufen", nicht_erreichbar)
    ziel, text = meldung(client.post(f"{ABRUFEN}/abrufen"), "fehler")
    assert ziel == ABRUFEN and text == "„Bestellungen“: Fehler – Anmeldung fehlgeschlagen."
    assert text in client.get(f"{ABRUFEN}?fehler={text}", headers=HTML).text

    # A rule from before E-244 that never got a target: the page says so
    # before the button is pressed, and fetching skips it.
    with SessionLocal() as session:
        session.get(MailRegel, 1).connectors = []
        session.commit()
    hinweis = "Die Regel „Bestellungen“ hat kein Ziel und wird übersprungen."
    seite = client.get(ABRUFEN, headers=HTML).text
    assert hinweis in seite and f'href="{REGELN}/1/bearbeiten?zurueck={ABRUFEN}"' in seite
    assert "kein Ziel" in client.get(REGELN, headers=HTML).text
    for adresse in (f"{ABRUFEN}/abrufen", f"{REGELN}/1/abrufen"):
        _, text = meldung(client.post(adresse), "fehler")
        assert text == hinweis, adresse

    # Rule switched off: nothing to fetch, with a way to the rules.
    client.post(f"{REGELN}/1/bearbeiten", data={k: v for k, v in REGEL.items() if k != "aktiv"})
    seite = client.get(ABRUFEN, headers=HTML).text
    assert "Keine Regel ist aktiv" in seite and 'action="/wareneingang/postfach/abrufen"' not in seite
    ziel, text = meldung(client.post(f"{ABRUFEN}/abrufen"), "fehler")
    assert text == "Keine aktive Regel an einem aktiven Postfach – nichts abgerufen."

    # Nothing set up at all: the page leads to the settings.
    client.post("/einstellungen/posteingang/postfaecher/1/loeschen")
    seite = client.get(ABRUFEN, headers=HTML).text
    assert "Noch nichts eingerichtet." in seite and 'href="/einstellungen/posteingang"' in seite


def test_einzelne_regel_abrufen_zum_ausprobieren(postfach):
    """In the list of rules one rule can be fetched on its own - also one
    that is switched off. What it finds waits on the page of daily work."""
    client, mails, abrufe = postfach
    assert f'action="{REGELN}/1/abrufen"' in client.get(REGELN, headers=HTML).text
    client.post(f"{REGELN}/1/bearbeiten", data={**{k: v for k, v in REGEL.items() if k != "aktiv"},
                                                "betreff_enthaelt": "", "absender_enthaelt": "shop"})

    ziel, text = meldung(client.post(f"{REGELN}/1/abrufen"))
    assert ziel == REGELN and text == "„Versandmails“: 0 geprüft, 0 passend."
    assert text in client.get(f"{REGELN}?erfolg={text}", headers=HTML).text
    assert abrufe == [("Testpostfach", 14)]

    mails.append(("shop@example.invalid", "Versandt", None, b"x"))
    ziel, text = meldung(client.post(f"{REGELN}/1/abrufen"))
    assert ziel == ABRUFEN and text == "„Versandmails“: 1 geprüft, 1 passend."
    assert "1 Mail gefunden" in client.get(ABRUFEN, headers=HTML).text
    assert client.post(f"{REGELN}/99/abrufen", headers=HTML).status_code == 404


def test_postfach_anlegen_in_einer_alten_datenbank(neue_installation):
    """A database from before E-191 has the column mailbox.zeitraum_tage,
    NOT NULL and without a default. Creating a mailbox failed there with an
    error page as long as the model did not know the column (E-245)."""
    from sqlalchemy import create_engine, text

    client = neue_installation()
    beispieldaten(client)
    from app.core.config import settings
    from app.models import Mailbox

    assert "zeitraum_tage" in Mailbox.__table__.columns
    # the table as such a database has it: the column is there and required
    engine = create_engine(settings.database_url)
    with engine.connect() as verbindung:
        spalte = [z for z in verbindung.execute(text("PRAGMA table_info(mailbox)")) if z[1] == "zeitraum_tage"]
    engine.dispose()
    assert spalte and spalte[0][3] == 1 and spalte[0][4] is None
    antwort = client.post(
        "/einstellungen/posteingang/postfaecher",
        data={"bezeichnung": "Zweites", "imap_host": "imap.invalid", "benutzername": "niemand",
              "kennwort": "kein-echtes-kennwort"},
    )
    assert antwort.status_code == 303
    assert "Zweites" in client.get("/einstellungen/posteingang", headers=HTML).text


def test_einrichten_auf_englisch(neue_installation, monkeypatch):
    """The four pages for setting up carry no German text any more (E-245),
    and what goes wrong is said in the language of the request."""
    client = neue_installation()
    beispieldaten(client)
    en = {"cookie": "sprache=en"}
    englisch = {**HTML, **en}

    erwartet = {
        "/einstellungen/posteingang": [
            "<h1>Mail inbox</h1>", "← Settings", "Manage rules", "<h2>Mailboxes</h2>", "· active ·", "1 rule",
            "Create a new mailbox", "stored in plain text", 'placeholder="e.g. T-Online"', "IMAP server",
            "Test connection", "Create mailbox", 'aria-label="Delete mailbox “Testpostfach”"',
            'href="/einstellungen/module">Settings → Modules</a>',
        ],
        "/einstellungen/posteingang/postfaecher/1": [
            "<title>Testpostfach – Mail inbox – Filament Depot</title>", "← Mail inbox", "Access data",
            "User name", "Password", "Off = its rules are skipped when fetching.", ">Save<", "<h2>Rules</h2>",
            "(active)", "Fetch order mails",
        ],
        REGELN: [
            "<h1>Rules</h1>", "sender contains “shop@example.invalid”", "last 30 days",
            "Target: Bambu Lab order mail", 'aria-label="Edit rule “', 'aria-label="Delete rule “',
            "Create a new rule", "All fields filled in must match (AND)", "Sender contains", "Subject contains",
            "Text contains", 'placeholder="e.g. bambulab.com"', "Create rule",
            "Expects a Bambu Lab shipping confirmation",
        ],
        f"{REGELN}/1/bearbeiten": [
            "<h1>Edit rule</h1>", "← Rules", ">Mailbox<", ">Name<", "Period (days)", "Mails found go to",
            "Bambu Lab order mail", "> Active<", ">Save<",
        ],
    }
    for adresse, texte in erwartet.items():
        seite = re.sub(r"\s+", " ", client.get(adresse, headers=englisch).text)
        assert "⟦" not in seite, adresse
        for text in texte:
            assert text in seite, (adresse, text)
    # the back link says "Back" when the form was opened from somewhere else
    assert "← Back" in client.get(f"{REGELN}/1/bearbeiten?zurueck=/wareneingang/postfach", headers=englisch).text
    # deleting asks in the language of the page
    frage = unescape(client.get("/einstellungen/posteingang", headers=englisch).text)
    assert re.search(r'data-rueckfrage="Really delete “[^"]+”\? All its rules are deleted with it\."', frage)

    # refused input
    ohne_kriterium = {"mailbox_id": "1", "bezeichnung": "Leer", "connectors": "bambu_bestellmail"}
    assert meldung(client.post(REGELN, data=ohne_kriterium, headers=en), "fehler")[1] == "Please enter at least one criterion."
    assert meldung(client.post(REGELN, data=ohne_kriterium), "fehler")[1] == "Bitte mindestens ein Kriterium angeben."
    fremd = {**REGEL, "mailbox_id": "99"}
    assert meldung(client.post(REGELN, data=fremd, headers=en), "fehler")[1] == "The chosen mailbox no longer exists."
    assert meldung(client.post(f"{REGELN}/1/bearbeiten", data=fremd), "fehler")[1] == "Das gewählte Postfach gibt es nicht mehr."
    assert client.get("/einstellungen/posteingang/postfaecher/99", headers=en).json() == {"detail": "Mailbox not found"}
    assert client.get(f"{REGELN}/99/bearbeiten").json() == {"detail": "Regel nicht gefunden"}

    # the test of the connection answers in the language of the request
    import imaplib

    def keine_verbindung(host, port):
        raise OSError("kein Netz")

    monkeypatch.setattr(imaplib, "IMAP4_SSL", keine_verbindung)
    zugang = {"imap_host": "imap.invalid", "benutzername": "niemand", "kennwort": "kein-echtes-kennwort"}
    test = "/einstellungen/posteingang/verbindungstest"
    assert client.post(test, data=zugang, headers=en).json() == {
        "ok": False, "fehler": "Connection to imap.invalid failed: kein Netz",
    }
    assert client.post(test, data=zugang).json()["fehler"] == "Verbindung zu imap.invalid fehlgeschlagen: kein Netz"


def test_bestellmails_abrufen_auf_englisch(postfach):
    client, mails, _ = postfach
    englisch = {**HTML, "cookie": "sprache=en"}
    mails.append(("shop@example.invalid", "Shipped", None, b"x"))
    client.post(f"{ABRUFEN}/abrufen")
    seite = client.get(ABRUFEN, headers=englisch).text
    for text in ["<h1>Fetch order mails</h1>", "Searches 1 mailbox with 1 rule.", "1 mail found",
                 "Read in selected", "Select all", "← Goods received"]:
        assert text in seite, text
    assert "⟦" not in seite and "Bestellmails" not in seite
    antwort = client.post(f"{ABRUFEN}/uebernehmen", data={"ausgewaehlt": "1"}, headers=englisch)
    assert meldung(antwort) == (ABRUFEN, "1 mail read in, 0 new items.")
