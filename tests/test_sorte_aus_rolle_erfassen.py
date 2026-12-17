"""E-292: a sort is missing while recording a roll - create it from
"Rolle erfassen" and carry on there."""

from __future__ import annotations

from seiten import HTML, beispieldaten


def test_neue_sorte_aus_rolle_erfassen(neue_installation):
    """From "Rolle erfassen" to "Neue Sorte" and back, with the new sort
    chosen and the settings of the form (location, inventory) kept."""
    client = neue_installation()
    beispieldaten(client)
    neu = client.get("/rollen/neu?location_id=1&inventur=1", headers=HTML).text
    assert 'href="/sorten/neu?weiter=/rollen/neu%3Flocation_id%3D1%26inventur%3D1"' in neu
    assert "Fehlt eine? Neue Sorte anlegen" in neu

    formular = client.get("/sorten/neu", params={"weiter": "/rollen/neu?location_id=1&inventur=1"}, headers=HTML).text
    assert 'name="weiter" value="/rollen/neu?location_id=1&amp;inventur=1"' in formular
    assert 'href="/rollen/neu?location_id=1&amp;inventur=1"' in formular  # the way back

    felder = {"manufacturer_id": "1", "name": "PETG HF", "color_name": "Blau", "material_id": "1"}
    antwort = client.post("/sorten/neu", data={**felder, "weiter": "/rollen/neu?location_id=1&inventur=1"})
    assert antwort.headers["location"] == "/rollen/neu?location_id=1&inventur=1&product_id=3"
    antwort = client.post("/sorten/neu", data={**felder, "color_name": "Grün", "weiter": "/rollen/neu"})
    assert antwort.headers["location"] == "/rollen/neu?product_id=4"
    # Only that page: any other address leads to the new sort as before.
    for fremd in ("https://example.com/rollen/neu", "//example.com", "/sorten"):
        antwort = client.post("/sorten/neu", data={**felder, "color_name": fremd[-5:], "weiter": fremd})
        assert antwort.headers["location"].startswith("/sorten/"), fremd
    assert 'name="weiter"' not in client.get("/sorten/neu", params={"weiter": "https://example.com"}, headers=HTML).text
