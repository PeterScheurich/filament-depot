"""The page "Wareneingang" (E-239): one place for "the parcel has arrived".

It builds nothing of its own - every tile opens a page that existed
before. Checked here: the tiles follow the modules, the numbers say what
is still waiting, and the two pages of daily work lead back here.
"""

from __future__ import annotations

import re

from seiten import HTML, SCHALTBARE_MODULE, beispieldaten, module_schalten
from test_konnektoren import positionen_anlegen

SEITE = "/wareneingang"
# Addresses of the tiles: always there / only while their module is on.
IMMER = ("/rollen/neu", "/sorten/neu")
JE_MODUL = {
    "mail_posteingang": "/wareneingang/postfach",
    "konnektoren": "/wareneingang/bambu-bestellmail",
    "katalog": "/katalog",
}
# The open positions are a step of their own, the same for every way in
# (E-240); they belong to the connectors module.
POSITIONEN = "/wareneingang/positionen"


def kacheln(seite: str) -> list[str]:
    """Addresses of the tiles of the page, in their order."""
    return re.findall(r'<a class="kachel" href="([^"]+)"', seite)


def test_wareneingang_fuehrt_zu_allen_wegen(neue_installation):
    client = neue_installation()
    beispieldaten(client)  # switches every module on

    seite = client.get(SEITE, headers=HTML).text
    assert "⟦" not in seite
    assert '<a href="/wareneingang" data-text="Wareneingang" aria-current="page">Wareneingang</a>' in seite  # the menu leads here
    assert kacheln(seite) == [
        "/wareneingang/postfach",
        "/wareneingang/bambu-bestellmail",
        "/rollen/neu",
        POSITIONEN,
        "/katalog",
        "/sorten/neu",
        "/etiketten",
    ]
    # What is still to be marked: rolls 2 and 4 have no tag (3 has one, 1 is
    # used up), the labels of 2, 3 and 4 are open.
    assert "2 Rollen ohne Tag · 3 Etiketten offen" in seite
    # The example data has read one order in: two positions wait. No mail
    # found in a mailbox waits to be selected.
    assert "2 offene Positionen" in seite and "wartet auf Auswahl" not in seite

    # Every tile leads to a page that answers.
    for adresse in kacheln(seite):
        assert client.get(adresse, headers=HTML).status_code == 200, adresse

    positionen_anlegen()
    assert "5 offene Positionen" in client.get(SEITE, headers=HTML).text
    # Worked through: the tile stays and says that nothing is left.
    for nummer in range(1, 6):
        client.post(f"{POSITIONEN}/{nummer}/verwerfen")
    seite = client.get(SEITE, headers=HTML).text
    assert "Keine offenen Positionen." in seite and POSITIONEN in kacheln(seite)


def test_wareneingang_zaehlt_wartende_mails(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    from app.core.db import SessionLocal
    from app.models import MailFund

    with SessionLocal() as session:
        session.add(MailFund(regel_id=1, absender="shop@example.invalid", betreff="Bestellung", rohdaten=b"x"))
        session.commit()
    assert "1 gefundene Mail wartet auf Auswahl" in client.get(SEITE, headers=HTML).text


def test_wareneingang_ohne_module(neue_installation):
    """Module off: its tile is gone (E-103). Without any module the page
    still leads to recording by hand - the base product."""
    client = neue_installation()
    beispieldaten(client)

    for key, adresse in JE_MODUL.items():
        module_schalten(client, aus=(key,))
        gefunden = kacheln(client.get(SEITE, headers=HTML).text)
        assert adresse not in gefunden, key
        assert all(fest in gefunden for fest in IMMER), key
        assert (POSITIONEN in gefunden) == (key != "konnektoren"), key

    # The list of rolls to mark is shared by NFC and the labels: it stays
    # while one of them is on and names only that one.
    module_schalten(client, aus=("nfc",))
    seite = client.get(SEITE, headers=HTML).text
    assert "/etiketten" in kacheln(seite)
    assert "3 Etiketten offen" in seite and "ohne Tag" not in seite
    module_schalten(client, aus=("etikettendruck",))
    seite = client.get(SEITE, headers=HTML).text
    assert "2 Rollen ohne Tag" in seite and "Etiketten offen" not in seite

    module_schalten(client, aus=SCHALTBARE_MODULE)
    seite = client.get(SEITE, headers=HTML).text
    assert kacheln(seite) == list(IMMER)
    # Then the number of the roll is the mark, and the page says so.
    assert "Jede Rolle hat eine Nummer" in seite
    assert '<a href="/rollen" data-text="Rollen">Rollen</a>' in seite and 'href="/einstellungen/module"' in seite


def test_wareneingang_wenn_alles_markiert_ist(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    module_schalten(client, aus=("etikettendruck",))
    for nummer in (2, 4):
        client.post(f"/rollen/{nummer}/tag-schreiben", data={"vorhandene_id": f"testtag0{nummer}"})
    assert "Alles markiert." in client.get(SEITE, headers=HTML).text


def test_wareneingang_auf_englisch(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    client.cookies.set("sprache", "en")
    seite = client.get(SEITE, headers=HTML).text
    assert "⟦" not in seite
    for text in (
        "<h1>Goods received</h1>",
        '<a href="/wareneingang" data-text="Goods received" aria-current="page">Goods received</a>',
        "Add by hand",
        "2 rolls without a tag · 3 labels pending",
    ):
        assert text in seite, text


def test_von_den_arbeitsseiten_zurueck_zum_wareneingang(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    for adresse in ("/wareneingang/bambu-bestellmail", "/wareneingang/postfach", POSITIONEN):
        seite = client.get(adresse, headers=HTML).text
        assert '<p class="zurueck-link"><a href="/wareneingang">← Wareneingang</a></p>' in seite, adresse
