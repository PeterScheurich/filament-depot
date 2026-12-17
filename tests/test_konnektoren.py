"""Connectors module: what happens to positions a connector has found
(E-216), on the one page for the open positions of every connector (E-240).

The example data reads in a made-up order mail (two positions, ids 1 and
2). More positions are put into the staging table directly, as a connector
would after reading an order (ids 3 to 5) - the repository contains no real
order mail.
"""

from __future__ import annotations

import re

from seiten import BESTELLMAIL, BESTELLNUMMER, HTML, beispieldaten, bestellmail_hochladen, module_schalten
from test_kernablaeufe import bestand

SEITE = "/wareneingang/positionen"  # the open positions of every connector
BAMBU = "/wareneingang/bambu-bestellmail"  # only takes in a file
# How the page shows a position: manufacturer, material and colour hint.
POSITION_BEKANNT = "<strong>Testhersteller PLA Basic, Signalrot</strong>"
POSITION_NEU = "<strong>Testhersteller PETG Unbekannt, Blau</strong>"


def positionen_anlegen() -> None:
    from app.core.db import SessionLocal
    from app.modules.konnektoren.basis import StagingVorschlag, vorschlaege_speichern

    def vorschlag(index: int, material: str, farbe: str, anzahl: int) -> StagingVorschlag:
        return StagingVorschlag(
            quellenverweis=f"TEST-1#{index}",
            rohtitel=f"{material} × {anzahl} — {farbe}",
            payload={
                "manufacturer_hint": "Testhersteller",
                "material_hint": material,
                "color_hint": farbe,
                "color_code": "",
                "supply_type": "spool",
                "quantity": anzahl,
                "net_weight_g": 1000,
                "order_number": "TEST-1",
            },
        )

    with SessionLocal() as session:
        neu = vorschlaege_speichern(
            session,
            "bambu_bestellmail",
            [
                vorschlag(0, "PLA Basic", "Signalrot", 2),  # matches sort 1 of the example data
                vorschlag(1, "PETG Unbekannt", "Blau", 1),  # no such sort yet
                vorschlag(2, "PLA Basic", "Signalrot", 1),
            ],
        )
        assert neu == 3
        # reading the same mail again must not create duplicates
        assert vorschlaege_speichern(session, "bambu_bestellmail", [vorschlag(0, "PLA Basic", "Signalrot", 2)]) == 0


def test_position_uebernehmen_verwerfen_und_sorte_vorausfuellen(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    positionen_anlegen()

    seite = client.get(SEITE, headers=HTML).text
    assert seite.count(POSITION_BEKANNT) == 2 and POSITION_NEU in seite
    # the page says why no sort was found for the unknown one
    assert "Material „PETG Unbekannt“ fehlt noch" in seite

    # Position 3: two rolls of an existing sort -> result list, stock + 2
    vorher = bestand(client, 1, 1)
    antwort = client.post(
        f"{SEITE}/3/uebernehmen",
        data={"product_id": "1", "location_id": "1", "supply_type": "spool", "zurueck": SEITE},
        headers=HTML,
    )
    assert antwort.status_code == 200 and "2 neue Rollen angelegt" in antwort.text
    assert "Zurück zu den offenen Positionen" in antwort.text
    assert f'href="{SEITE}"' in antwort.text  # ... which is this page
    assert bestand(client, 1, 1) == vorher + 2
    # sending the same form again (reload) must not create rolls again
    antwort = client.post(
        f"{SEITE}/3/uebernehmen", data={"product_id": "1", "location_id": "1", "supply_type": "spool"}
    )
    assert antwort.status_code == 303 and antwort.headers["location"] == SEITE
    assert bestand(client, 1, 1) == vorher + 2

    # Position 5: one roll -> straight to the roll, with the way back
    antwort = client.post(
        f"{SEITE}/5/uebernehmen",
        data={"product_id": "1", "location_id": "1", "supply_type": "refill", "zurueck": SEITE},
    )
    assert antwort.status_code == 303 and antwort.headers["location"].startswith("/rollen/")
    assert antwort.headers["location"].endswith("?zurueck=/wareneingang/positionen")

    # an unknown delivery form is answered with a message, not an error page
    antwort = client.post(
        f"{SEITE}/4/uebernehmen", data={"product_id": "1", "location_id": "1", "supply_type": "kiste"}
    )
    assert antwort.status_code == 303 and antwort.headers["location"].startswith(f"{SEITE}?fehler=")
    assert "Bitte eine Lieferform" in client.get(antwort.headers["location"], headers=HTML).text

    # Position 4 has no sort yet: the form for a new sort opens pre-filled
    formular = client.get("/sorten/neu?staging_id=4", headers=HTML).text
    assert 'value="PETG Unbekannt"' in formular and 'value="Blau"' in formular

    # ... and can be discarded; then nothing of that order is left to do
    assert client.post(f"{SEITE}/4/verwerfen").status_code == 303
    seite = client.get(SEITE, headers=HTML).text
    assert POSITION_BEKANNT not in seite and POSITION_NEU not in seite
    assert "Bestellung TEST-1" not in seite

    # The two positions of the mail are left. Once they are gone too, the
    # page says so.
    assert f"Bestellung {BESTELLNUMMER}" in seite
    for nummer in (1, 2):
        assert client.post(f"{SEITE}/{nummer}/verwerfen").status_code == 303
    assert "Keine offenen Positionen" in client.get(SEITE, headers=HTML).text
    # A position that does not exist never gives an error page.
    for adresse in (f"{SEITE}/999/verwerfen", f"{SEITE}/999/uebernehmen"):
        antwort = client.post(adresse, data={"product_id": "1", "location_id": "1", "supply_type": "spool"})
        assert antwort.status_code == 303 and antwort.headers["location"] == SEITE, adresse


def test_positionen_stehen_je_bestellung_mit_nummer_und_datum(neue_installation):
    """One list for every way in (E-240), grouped by order: number and date
    tell one parcel from another."""
    client = neue_installation()
    beispieldaten(client)  # reads in the made-up mail of 2026-11-12
    positionen_anlegen()  # order TEST-1, put in directly: no date of a mail

    seite = client.get(SEITE, headers=HTML).text
    assert "⟦" not in seite
    koepfe = [kopf.strip() for kopf in re.findall(r'<h2 class="bestellung-kopf">(.*?)</h2>', seite, flags=re.S)]
    assert koepfe == [f"Bestellung {BESTELLNUMMER}", "Bestellung TEST-1"]
    daten = [zeile.strip() for zeile in re.findall(r'<p class="product-sub bestellung-datum">(.*?)</p>', seite, flags=re.S)]
    assert daten[0] == "Mail vom 12.11.2026"
    assert daten[1].startswith("Eingelesen am ")
    # What the mail said: both positions, with what was recognized.
    assert "<strong>Bambu Lab PLA Basic, Jadeweiß</strong>" in seite
    assert "Menge: 2 · Lieferform: Nachfüllung · 1000 g" in seite
    assert "Menge: 1 · Lieferform: Spule · 1000 g" in seite
    assert "Hersteller „Bambu Lab“ fehlt noch" in seite

    # A position without an order number gets a heading that says so.
    from app.core.db import SessionLocal
    from app.modules.konnektoren.basis import StagingVorschlag, vorschlaege_speichern

    with SessionLocal() as session:
        vorschlaege_speichern(
            session,
            "bambu_bestellmail",
            [StagingVorschlag("unbekannt#0", "ohne Nummer", {
                "manufacturer_hint": "Testhersteller", "material_hint": "PLA Basic", "color_hint": "Signalrot",
                "supply_type": None, "quantity": 1, "net_weight_g": 1000, "order_number": "unbekannt",
            })],
        )
    seite = client.get(SEITE, headers=HTML).text
    assert "Ohne Bestellnummer" in seite and "Bestellung unbekannt" not in seite
    assert "Lieferform: nicht erkannt" in seite


def test_hochladen_fuehrt_zu_den_offenen_positionen(neue_installation):
    client = neue_installation()
    beispieldaten(client)  # has read the mail in once

    # The page of the connector only takes in a file and points to the list.
    bambu = client.get(BAMBU, headers=HTML).text
    assert "Mail hochladen" in bambu and "Übernehmen</button>" not in bambu
    assert f'<a class="ziel-24" href="{SEITE}">2 offene Positionen ansehen</a>' in bambu

    # The same mail again: nothing new, so stay where another file can be chosen.
    antwort = client.post(f"{BAMBU}/hochladen", files={"datei": ("bestellung.eml", BESTELLMAIL, "message/rfc822")})
    assert antwort.status_code == 303 and antwort.headers["location"].startswith(f"{BAMBU}?erfolg=")
    assert "Keine neuen Positionen erkannt" in client.get(antwort.headers["location"], headers=HTML).text

    # A new order: straight on to the positions, with the number said.
    andere = BESTELLMAIL.replace(BESTELLNUMMER.encode(), b"DE999999999999999999")
    antwort = client.post(f"{BAMBU}/hochladen", files={"datei": ("zweite.eml", andere, "message/rfc822")})
    assert antwort.status_code == 303 and antwort.headers["location"].startswith(f"{SEITE}?erfolg=")
    seite = client.get(antwort.headers["location"], headers=HTML).text
    assert "2 neue Positionen erkannt." in seite and "Bestellung DE999999999999999999" in seite

    # A mail without a date still works; then the day it was read in is shown.
    ohne_datum = BESTELLMAIL.replace(b"Date: Thu, 12 Nov 2026 09:30:00 +0100\r\n", b"").replace(
        BESTELLNUMMER.encode(), b"DE888888888888888888"
    )
    assert client.post(f"{BAMBU}/hochladen", files={"datei": ("dritte.eml", ohne_datum, "message/rfc822")}).status_code == 303
    seite = client.get(SEITE, headers=HTML).text
    assert seite.count("Mail vom 12.11.2026") == 2 and seite.count("Eingelesen am ") == 1


def test_gefundene_mails_fuehren_zu_den_offenen_positionen(neue_installation):
    """The mail inbox hands what it found to a connector - and then leads
    to the same page as an uploaded file (E-240)."""
    client = neue_installation()
    beispieldaten(client)
    from app.core.db import SessionLocal
    from app.models import MailFund

    def fund_anlegen(nummer: bytes) -> int:
        with SessionLocal() as session:
            fund = MailFund(
                regel_id=1, absender="shop@example.invalid", betreff="Versandt",
                rohdaten=BESTELLMAIL.replace(BESTELLNUMMER.encode(), nummer), connectors=["bambu_bestellmail"],
            )
            session.add(fund)
            session.commit()
            return fund.id

    # Nothing new in it (the order is known): stay on the page of the mail inbox.
    antwort = client.post("/wareneingang/postfach/uebernehmen", data={"ausgewaehlt": str(fund_anlegen(BESTELLNUMMER.encode()))})
    assert antwort.status_code == 303
    assert antwort.headers["location"].startswith("/wareneingang/postfach?erfolg=")

    # A new order: on to the open positions.
    antwort = client.post("/wareneingang/postfach/uebernehmen", data={"ausgewaehlt": str(fund_anlegen(b"DE777777777777777777"))})
    assert antwort.status_code == 303 and antwort.headers["location"].startswith(f"{SEITE}?erfolg=")
    seite = client.get(antwort.headers["location"], headers=HTML).text
    assert "1 Mail eingelesen, 2 neue Positionen." in seite
    assert "Bestellung DE777777777777777777" in seite


def test_unlesbare_datei_gibt_meldung(neue_installation):
    client = neue_installation()
    antwort = client.post(f"{BAMBU}/hochladen", files={"datei": ("unsinn.eml", b"\x00\x01 kein Mailformat", "message/rfc822")})
    assert antwort.status_code == 303
    assert antwort.headers["location"].startswith(f"{BAMBU}?")
    assert "erfolg=" in antwort.headers["location"] or "fehler=" in antwort.headers["location"]
    assert client.get(BAMBU, headers=HTML).status_code == 200
    assert "Keine offenen Positionen" in client.get(SEITE, headers=HTML).text


def test_konnektoren_aus_sorte_wird_nicht_aus_position_vorausgefuellt(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    positionen_anlegen()
    module_schalten(client, aus=("konnektoren",))
    formular = client.get("/sorten/neu?staging_id=4", headers=HTML)
    assert formular.status_code == 200
    assert 'value="PETG Unbekannt"' not in formular.text
    assert "Konnektoren sind ausgeschaltet" in formular.text
    # The page of the positions belongs to the module and is gone with it.
    antwort = client.get(SEITE, headers=HTML)
    assert antwort.status_code == 403 and "ausgeschaltet" in antwort.text
    assert client.post(f"{SEITE}/3/verwerfen").status_code == 403


def test_konnektoren_auf_englisch(neue_installation):
    """Step 3 of the languages (E-221): the pages of the module."""
    client = neue_installation()
    beispieldaten(client)
    positionen_anlegen()
    englisch = {**HTML, "cookie": "sprache=en"}

    bambu = client.get(BAMBU, headers=englisch).text
    assert "⟦" not in bambu
    for text in ["← Goods received", "<h1>Bambu Lab order mail as a file</h1>", "Upload mail", "View 5 open items"]:
        assert text in bambu, text

    seite = client.get(SEITE, headers=englisch).text
    assert "⟦" not in seite
    for text in ["← Goods received", "<h1>Open items</h1>", f"Order {BESTELLNUMMER}", "Mail of Nov 12, 2026",
                 "Quantity: 2 · Supply type: Spool · 1000 g", ">Add</button>", ">Discard</button>",
                 'data-rueckfrage="Discard this item?"',
                 "No matching filament found – the material “PETG Unbekannt” is still missing."]:
        assert text in seite, text
    assert POSITION_BEKANNT in seite  # what the mail said stays as it is
    deutsch = client.get(SEITE, headers=HTML).text
    assert "Menge: 2 · Lieferform: Spule · 1000 g" in deutsch
    assert "Keine passende Sorte gefunden – Material „PETG Unbekannt“ fehlt noch." in deutsch
