"""Inventory check (A-72 to A-74, E-275): start it for a location, count
rolls by opening their page or by hand, decide about what is missing,
finish it - and the module "Inventur" gone when it is off."""

from __future__ import annotations

import re

from seiten import HTML, beispieldaten, module_schalten


def stand(client) -> str:
    return client.get("/inventur", headers=HTML).text


def test_inventur_von_start_bis_abschluss(neue_installation):
    client = neue_installation()
    beispieldaten(client)  # location 1: rolls 2 and 3 (1 is used up); location 2: roll 4
    bestand = client.get("/?location_id=1", headers=HTML).text
    assert 'action="/inventur/starten"' in bestand and "Inventur starten" in bestand
    assert client.post("/inventur/starten", data={"location_id": "1"}).headers["location"] == "/inventur"
    # only one at a time
    zweite = client.post("/inventur/starten", data={"location_id": "2"})
    assert "fehler=" in zweite.headers["location"]
    assert "Inventur fortsetzen" in client.get("/?location_id=2", headers=HTML).text

    seite = stand(client)
    assert "<h1>Inventur Werkstatt</h1>" in seite and "0 von 2 gefunden" in seite
    # The roll page counts by script, not by being looked at.
    rolle = client.get("/rollen/3", headers=HTML).text
    assert 'id="inventur-hinweis"' in rolle and 'fetch("/inventur/fund"' in rolle
    assert "0 von 2 gefunden" in stand(client)

    # Opened: counted once, however often.
    for _ in range(2):
        antwort = client.post("/inventur/fund", data={"item_id": "3"}).json()
    assert antwort["status"] == "gefunden" and antwort["nummer"] == 3
    assert (antwort["standort"], antwort["gebucht_in"], antwort["gefunden"], antwort["gebucht"]) == ("Werkstatt", "Werkstatt · Kiste 1", 1, 2)
    # A roll of another location, and a used-up one.
    assert client.post("/inventur/fund", data={"item_id": "4"}).json()["status"] == "fremd"
    assert client.post("/inventur/fund", data={"item_id": "1"}).json()["status"] == "verbraucht"
    seite = stand(client)
    assert "Gefunden, aber anderswo gebucht (1)" in seite and "Gefunden, aber als verbraucht gebucht (1)" in seite

    # By hand (A-73), and taken back.
    client.post("/inventur/vorhanden/2")
    assert "2 von 2 gefunden" in stand(client)
    entfernt = client.post("/inventur/fund/2/entfernen", headers={"accept": "application/json"})
    assert entfernt.json() == {"status": "entfernt"}
    assert "1 von 2 gefunden" in stand(client)

    # Deciding (A-74): move the foreign roll here, report the missing one as used up.
    assert re.search(r'action="/inventur/rolle/2/verbraucht"\s+data-rueckfrage=', stand(client))
    client.post("/inventur/rolle/4/umlagern", data={"ziel": "1"})
    client.post("/inventur/rolle/2/verbraucht")
    seite = stand(client)
    assert "2 von 2 gefunden" in seite  # roll 4 is booked here now and was found; roll 2 is used up

    # Finish: only date and result stay, shown at the location.
    antwort = client.post("/inventur/abschliessen")
    assert antwort.headers["location"] == "/?location_id=1"
    bestand = client.get("/?location_id=1", headers=HTML).text
    assert re.search(r"Zuletzt geprüft am [\d.]+: 2 von 2 gefunden", bestand)
    assert "Gerade läuft keine Inventur." in stand(client)
    assert client.post("/inventur/fund", data={"item_id": "3"}).json() == {"status": "keine"}
    assert 'id="inventur-hinweis"' not in client.get("/rollen/3", headers=HTML).text


def test_inventur_verwerfen_und_modul_aus(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    client.post("/inventur/starten", data={"location_id": "1"})
    client.post("/inventur/fund", data={"item_id": "3"})
    assert re.search(r'action="/inventur/verwerfen" data-rueckfrage=', stand(client))
    client.post("/inventur/verwerfen")
    assert "Gerade läuft keine Inventur." in stand(client)
    assert "noch nie geprüft" in stand(client)  # a discarded check leaves no result

    client.post("/inventur/starten", data={"location_id": "1"})
    module_schalten(client, aus=("inventur",))
    assert client.get("/inventur", headers=HTML).status_code == 403
    assert client.post("/inventur/fund", data={"item_id": "3"}).status_code == 403
    assert "inventur" not in client.get("/rollen/3", headers=HTML).text.split("</header>")[1]
    assert "/inventur" not in client.get("/?location_id=1", headers=HTML).text


def test_inventur_liest_tags(neue_installation):
    """E-278: the inventory page reads a tag and counts the roll it is
    assigned to - only with the NFC module on."""
    client = neue_installation()
    beispieldaten(client)
    tag_3 = client.post("/rollen/3/tag-schreiben").json()["tag_id"]
    tag_4 = client.post("/rollen/4/tag-schreiben").json()["tag_id"]
    assert client.post("/inventur/tag", data={"tag_id": tag_3}).json() == {"status": "keine"}

    client.post("/inventur/starten", data={"location_id": "1"})
    seite = stand(client)
    assert 'id="tag-lesen-knopf" data-aendern' in seite and 'id="dauerlesen"' in seite
    assert "/static/nfc_leser.js" in seite

    antwort = client.post("/inventur/tag", data={"tag_id": tag_3}).json()
    assert (antwort["status"], antwort["nummer"], antwort["gefunden"], antwort["gebucht"]) == ("gefunden", 3, 1, 2)
    assert antwort["sorte"]  # manufacturer, name and colour, for the message
    assert client.post("/inventur/tag", data={"tag_id": tag_4}).json()["status"] == "fremd"
    assert client.post("/inventur/tag", data={"tag_id": "fremd123"}).json() == {"status": "unbekannt"}
    assert client.post("/inventur/tag", data={"tag_id": ""}).json() == {"status": "unbekannt"}
    assert "1 von 2 gefunden" in stand(client)

    # E-279: the address on the tag. Another host whose roll number does not
    # fit the ID's roll here: another installation, not counted - even if
    # the ID is known here.
    def gelesen(tag_id, adresse):
        return client.post("/inventur/tag", data={"tag_id": tag_id, "adresse": adresse}).json()

    assert gelesen(tag_3, "https://filament-test.example/rollen/7") == {
        "status": "andere_installation", "adresse": "https://filament-test.example"}
    assert gelesen("fremd123", "https://filament-test.example/rollen/3")["status"] == "andere_installation"
    # The same installation under a second name: ID and roll number agree.
    assert gelesen(tag_3, "http://localhost:8000/rollen/3")["status"] == "gefunden"
    # This host: by the ID, as before.
    assert gelesen("fremd123", "http://testserver/rollen/3") == {"status": "unbekannt"}
    tag_2 = client.post("/rollen/2/tag-schreiben").json()["tag_id"]
    assert gelesen(tag_2, "http://testserver/rollen/2")["status"] == "gefunden"
    assert "2 von 2 gefunden" in stand(client)

    # Without NFC: no button, and the address answers as if it did not exist.
    module_schalten(client, aus=("nfc",))
    assert 'id="tag-lesen-knopf"' not in stand(client) and "nfc_leser.js" not in stand(client)
    assert client.post("/inventur/tag", data={"tag_id": tag_3}).status_code == 404


def test_inventur_eines_lagers(neue_installation):
    """E-279: a check may cover one storage only. A roll of another storage
    of the same location counts as booked elsewhere and can be moved into
    the checked storage; a missing one can go to another storage."""
    client = neue_installation()
    beispieldaten(client)  # Werkstatt uses storages: rolls 2 and 3 in "Kiste 1", "Kiste 2" empty
    bestand = client.get("/?location_id=1", headers=HTML).text
    assert 'name="storage_id"' in bestand and ">Inventur: Lager Kiste 2</option>" in bestand
    assert 'name="storage_id"' not in client.get("/?location_id=2", headers=HTML).text  # Keller: no storages

    client.post("/inventur/starten", data={"location_id": "1", "storage_id": "1"})
    seite = stand(client)
    assert "<h1>Inventur Werkstatt · Kiste 1</h1>" in seite and "0 von 2 gefunden" in seite
    assert '<option value="1:2">Werkstatt · Kiste 2</option>' in seite and '<option value="2">Keller</option>' in seite
    # A missing roll goes to the other storage, and is no longer expected here.
    client.post("/inventur/rolle/2/umlagern", data={"ziel": "1:2"})
    assert "0 von 1 gefunden" in stand(client)
    client.post("/inventur/fund", data={"item_id": "3"})
    client.post("/inventur/abschliessen")
    bestand = client.get("/?location_id=1", headers=HTML).text
    assert re.search(r"Zuletzt geprüft am [\d.]+ \(Lager Kiste 1\): 1 von 1 gefunden", bestand)

    client.post("/inventur/starten", data={"location_id": "1", "storage_id": "2"})
    assert "<h1>Inventur Werkstatt · Kiste 2</h1>" in stand(client)
    antwort = client.post("/inventur/fund", data={"item_id": "3"}).json()
    assert (antwort["status"], antwort["gebucht_in"]) == ("fremd", "Werkstatt · Kiste 1")
    seite = stand(client)
    assert 'name="ziel" value="1:2"' in seite  # "Hierher umlagern" into this storage
    client.post("/inventur/rolle/3/umlagern", data={"ziel": "1:2"})
    assert "2 von 2 gefunden" not in stand(client) and "1 von 2 gefunden" in stand(client)  # roll 2 is here too now

    # A storage of another location, or nonsense, starts a check of the whole location.
    client.post("/inventur/verwerfen")
    client.post("/inventur/starten", data={"location_id": "2", "storage_id": "1"})
    assert "<h1>Inventur Keller</h1>" in stand(client)


def test_rolle_aus_der_inventur_erfassen(neue_installation):
    """E-279: a roll in hand that the app does not know yet is recorded from
    the inventory page - with its location and storage - and counts as
    found at once. Recorded the usual way, it does not."""
    client = neue_installation()
    beispieldaten(client)
    client.post("/inventur/starten", data={"location_id": "1", "storage_id": "2"})
    assert re.search(r'href="/rollen/neu\?location_id=1&(amp;)?storage_id=2&(amp;)?inventur=1"', stand(client))
    formular = client.get("/rollen/neu?location_id=1&storage_id=2&inventur=1", headers=HTML).text
    assert 'name="inventur" value="true"' in formular and 'href="/inventur"' in formular
    assert 'name="inventur"' not in client.get("/rollen/neu?location_id=1", headers=HTML).text

    daten = {"product_id": "1", "location_id": "1", "storage_id": "2", "supply_type": "spool", "quantity": "2"}
    client.post("/rollen/neu", data={**daten, "inventur": "true"})
    assert "2 von 2 gefunden" in stand(client)
    client.post("/rollen/neu", data=daten)
    assert "2 von 4 gefunden" in stand(client)  # two more, not counted
