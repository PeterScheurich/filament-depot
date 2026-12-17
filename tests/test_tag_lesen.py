"""E-288: "Tag lesen" on the roll list - a roll with a tag in hand, which
one is it? Without an inventory check, on the PC (USB helper) as on the
phone (Web NFC)."""

from __future__ import annotations

from pathlib import Path

from seiten import HTML, beispieldaten, module_schalten


def test_tag_lesen_findet_die_rolle(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    tag_3 = client.post("/rollen/3/tag-schreiben").json()["tag_id"]

    seite = client.get("/rollen", headers=HTML).text
    assert 'id="tag-lesen-knopf"' in seite and "Tag lesen" in seite
    assert "/static/nfc_leser.js" in seite and "NfcLeser.tagFinden(" in seite
    leser = (Path(__file__).resolve().parent.parent / "app" / "static" / "nfc_leser.js").read_text(encoding="utf-8")
    assert 'fetch("/tags/finden?' in leser
    # Only looks something up - stays usable for an account that may only read.
    assert 'id="tag-lesen-knopf" data-aendern' not in seite

    def finden(**werte):
        return client.get("/tags/finden", params=werte).json()

    # Number and sort are for "Tags umschreiben" (E-295).
    rolle_3 = {"status": "rolle", "pfad": "/rollen/3", "nummer": 3, "sorte": "Testhersteller PLA Basic, Signalrot"}
    assert finden(tag_id=tag_3) == rolle_3
    assert finden(tag_id=f"  {tag_3} ") == rolle_3
    assert finden(tag_id="fremd123") == {"status": "unbekannt", "tag_id": "fremd123"}
    assert finden(tag_id="") == {"status": "unbekannt", "tag_id": ""}
    assert finden() == {"status": "unbekannt", "tag_id": ""}

    # E-279, shared with the inventory: the address on the tag.
    assert finden(tag_id=tag_3, adresse="https://filament-test.example/rollen/7") == {
        "status": "andere_installation", "adresse": "https://filament-test.example"}
    assert finden(tag_id=tag_3, adresse="http://localhost:8000/rollen/3")["status"] == "rolle"
    assert finden(tag_id=tag_3, adresse="http://testserver/rollen/3")["status"] == "rolle"

    # A tag moved to another roll leads to the new one.
    client.post("/rollen/2/tag-schreiben", data={"vorhandene_id": tag_3, "bestaetigt": "true"})
    assert finden(tag_id=tag_3) == {**rolle_3, "pfad": "/rollen/2", "nummer": 2}

    # Looking up does not count in a running inventory check.
    client.post("/inventur/starten", data={"location_id": "1"})
    finden(tag_id=tag_3)
    assert "0 von 2 gefunden" in client.get("/inventur", headers=HTML).text


def test_tag_lesen_ohne_nfc_verschwunden(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    module_schalten(client, aus=("nfc",))
    seite = client.get("/rollen", headers=HTML).text
    assert 'id="tag-lesen-knopf"' not in seite and "nfc_leser.js" not in seite
    assert client.get("/tags/finden", params={"tag_id": "x"}).status_code == 403
