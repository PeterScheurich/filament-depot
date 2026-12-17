"""History of a roll (Verlauf je Rolle, E-285; A-32 log of relocations):
every action on a roll leaves an entry, the roll page shows them newest
first, entries of a switched-off module disappear with it, and rolls from
before the history get theirs from their timestamps at start-up."""

from __future__ import annotations

import re
from html import unescape

from seiten import HTML, beispieldaten, module_schalten
from test_konnektoren import SEITE as POSITIONEN, positionen_anlegen


def verlauf(client, rolle: int) -> list[str]:
    """The entries on the roll page, newest first, without the time."""
    seite = client.get(f"/rollen/{rolle}", headers=HTML).text
    teil = seite.split('id="verlauf-titel"', 1)[1].split("</section>", 1)[0]
    return [unescape(t) for t in re.findall(r"</time> <span>(.*?)</span>", teil)]


def test_jede_aktion_hinterlaesst_einen_eintrag(neue_installation):
    client = neue_installation()
    beispieldaten(client)  # roll 2: Werkstatt · Kiste 1, unpacked, 640 g
    for adresse, felder in (
        ("/rollen/2/umlagern", {"location_id": "2"}),
        ("/rollen/2/umlagern", {"location_id": "2"}),  # same place: nothing to note
        ("/rollen/2/umlagern", {"location_id": "1"}),
        ("/rollen/2/lager", {"storage_id": "2"}),
        ("/rollen/2/restmenge", {"remaining_amount": "412.5", "remaining_unit": "g"}),
        ("/rollen/2/restmenge", {"remaining_amount": "412.5", "remaining_unit": "g"}),  # unchanged
        ("/rollen/2/lieferform", {"supply_type": "refill"}),
        ("/rollen/2/verpacken", {}),
        ("/rollen/2/auspacken", {}),
    ):
        assert client.post(adresse, data=felder).status_code == 303
    assert client.post("/etiketten/als-gedruckt", data={"item_ids": ["2"]}).status_code == 303
    assert client.post("/rollen/2/verbraucht").status_code == 303

    assert verlauf(client, 2) == [
        "Als verbraucht gemeldet",
        "Etikett als gedruckt markiert",
        "Ausgepackt – in Nutzung",
        "Wieder verpackt",
        "Lieferform geändert von Spule auf Nachfüllung",
        "Restmenge geändert von 640 g auf 412,5 g",
        "Lager gewechselt von Kiste 1 nach Kiste 2",
        "Umgelagert von Keller nach Werkstatt · Kiste 1",
        "Umgelagert von Werkstatt · Kiste 1 nach Keller",
        "Restmenge geändert von keine Angabe auf 640 g",
        "Ausgepackt – in Nutzung",
        "Erfasst in Werkstatt · Kiste 1",
    ]
    # The tag of roll 3 comes from the tag assignments, not stored twice.
    assert verlauf(client, 3) == ["Tag testtag01 zugewiesen", "Erfasst in Werkstatt · Kiste 1"]


def test_inventur_und_wareneingang(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    # Inventory check: roll 3 found, roll 2 not - it is used up from there;
    # roll 4 (Keller) is moved here.
    client.post("/inventur/starten", data={"location_id": "1"})
    client.post("/inventur/fund", data={"item_id": "3"})
    client.post("/inventur/rolle/2/verbraucht")
    client.post("/inventur/rolle/4/umlagern", data={"ziel": "1:2"})
    assert "Bei der Inventur gefunden (Werkstatt)" not in verlauf(client, 3)  # still running
    client.post("/inventur/abschliessen")
    assert verlauf(client, 3)[0] == "Bei der Inventur gefunden (Werkstatt)"
    assert verlauf(client, 2)[0] == "Als verbraucht gemeldet"
    assert verlauf(client, 4)[0] == "Umgelagert von Keller nach Werkstatt · Kiste 2"

    # Rolls from an order (connector) are noted as recorded as well.
    positionen_anlegen()
    antwort = client.post(f"{POSITIONEN}/3/uebernehmen",
                          data={"product_id": "1", "location_id": "2", "supply_type": "spool"})
    assert antwort.status_code in (200, 303)
    from app.core.db import SessionLocal
    from app.models.item import Item
    with SessionLocal() as session:
        neueste = max(item.id for item in session.query(Item))
    assert verlauf(client, neueste) == ["Erfasst in Keller"]


def test_modul_aus_nimmt_seine_eintraege_mit(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    client.post("/etiketten/als-gedruckt", data={"item_ids": ["3"]})
    assert len(verlauf(client, 3)) == 3
    module_schalten(client, aus=("nfc", "etikettendruck"))
    assert verlauf(client, 3) == ["Erfasst in Werkstatt · Kiste 1"]


def test_vorhandene_rollen_bekommen_ihren_verlauf_beim_start(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    from app.core.db import SessionLocal
    from app.core.migrationen import nacharbeiten_ausfuehren
    from app.models.item_event import ItemEvent

    with SessionLocal() as session:
        session.query(ItemEvent).delete()  # as before the history existed
        session.commit()
        assert nacharbeiten_ausfuehren(session)
        assert not nacharbeiten_ausfuehren(session)  # only once
    # Roll 1 was unpacked and used up; where it was recorded is not known.
    assert verlauf(client, 1) == ["Als verbraucht gemeldet", "Ausgepackt – in Nutzung", "Erfasst"]


def test_geloeschte_rolle_und_datensicherung(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    sicherung = client.get("/einstellungen/export").json()
    assert any(e["item_id"] == 3 for e in sicherung["item_events"])
    # A packed roll found in a running check can still be deleted.
    client.post("/inventur/starten", data={"location_id": "1"})
    client.post("/inventur/fund", data={"item_id": "3"})
    assert client.post("/rollen/3/loeschen").status_code == 303
    from app.core.db import SessionLocal
    from app.models.item_event import ItemEvent
    with SessionLocal() as session:
        assert session.query(ItemEvent).filter(ItemEvent.item_id == 3).count() == 0


def test_verlauf_auf_englisch(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    client.cookies.set("sprache", "en")
    assert verlauf(client, 2) == [
        "Remaining amount changed from not given to 640 g",
        "Unpacked – in use",
        "Recorded at Werkstatt · Kiste 1",
    ]
