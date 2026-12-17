"""Catalogue module (E-218). The catalogue itself is never fetched from the
internet: the tests put a small list of their own in its place and count
how often the app would have loaded the real one.
"""

from __future__ import annotations

import pytest

from seiten import HTML, beispieldaten, module_schalten


@pytest.fixture
def katalog(neue_installation, monkeypatch):
    """A fresh installation with example data and a stand-in catalogue.
    Returns (client, aufrufe); `aufrufe` grows with every loading of the list."""
    client = neue_installation()
    beispieldaten(client)
    import app.modules.katalog.source as source

    def eintrag(nummer: str, hersteller: str, farbe: str, material: str, hexwert: str):
        return source.KatalogEintrag(
            id=nummer, manufacturer=hersteller, name=farbe, material=material, color_hex=hexwert,
            weight=1000.0, diameter=1.75, spool_weight=250.0,
            extruder_temp_min=190.0, extruder_temp_max=230.0, bed_temp_min=35.0, bed_temp_max=45.0,
        )

    liste = [
        eintrag("k1", "Testhersteller", "Signalrot", "PLA", "c1121f"),
        eintrag("k2", "Testhersteller", "Himmelblau", "PLA", "3a86ff"),
        eintrag("k3", "Anderer Hersteller", "Schwarz", "PETG", "000000"),
    ]
    aufrufe: list[int] = []

    def laden():
        aufrufe.append(1)
        return liste

    monkeypatch.setattr(source, "_abrufen", laden)
    monkeypatch.setattr(source, "_cache", None)
    return client, aufrufe


def test_katalog_durchsuchen_und_vorschlaege(katalog):
    client, aufrufe = katalog

    # The catalog is on, but not in the menu (E-243): "Wareneingang" and
    # "Neue Sorte" lead to it, and both of its pages lead back.
    start = client.get("/", headers=HTML).text
    assert 'href="/katalog"' not in start and 'href="/wareneingang"' in start
    for adresse in ("/wareneingang", "/sorten/neu"):
        assert 'href="/katalog"' in client.get(adresse, headers=HTML).text, adresse
    rueckweg = '<a href="/wareneingang">← Wareneingang</a>'

    # First visit: the page only announces the loading, it does not wait for it.
    laden = client.get("/katalog", headers=HTML)
    assert laden.status_code == 200 and rueckweg in laden.text
    assert aufrufe == []
    assert client.post("/katalog/laden").status_code < 400
    assert aufrufe == [1]

    seite = client.get("/katalog?hersteller=Testhersteller", headers=HTML).text
    assert "Signalrot" in seite and "Himmelblau" in seite and "Schwarz" not in seite
    assert rueckweg in seite

    # Master data: only what is missing is suggested.
    hersteller = client.get("/hersteller/katalog-vorschlaege", headers=HTML).text
    assert "Anderer Hersteller" in hersteller and "Testhersteller" not in hersteller
    assert "PETG" in client.get("/materialien/katalog-vorschlaege", headers=HTML).text

    # Colours to click on in the form for a sort.
    farben = client.get("/api/katalog-farben?manufacturer_id=1&material_id=1").json()["farben"]
    assert {"name": "Himmelblau", "hex": "#3a86ff"} in farben
    assert all(farbe["name"] != "Schwarz" for farbe in farben)

    # A catalogue entry pre-fills the form; saving keeps where it came from.
    formular = client.get("/sorten/neu?katalog_id=k2", headers=HTML).text
    assert 'value="Himmelblau"' in formular and 'name="katalog_id" value="k2"' in formular
    antwort = client.post(
        "/sorten/neu",
        data={"manufacturer_id": "1", "name": "PLA", "color_name": "Himmelblau", "color_hex": "#3a86ff",
              "color_hex_bestaetigt": "on", "material_id": "1", "katalog_id": "k2",
              "extruder_temp_min_c": "190", "extruder_temp_max_c": "230"},
    )
    assert antwort.status_code == 303, antwort.text[:300]
    assert "aus Katalog" in client.get(antwort.headers["location"], headers=HTML).text
    assert aufrufe == [1]  # loaded once, then kept for a while


def test_katalog_aus_rolle_erfassen(katalog):
    """E-292: "Rolle erfassen" -> "Neue Sorte" -> catalog -> take over ->
    save leads back to "Rolle erfassen" with the new sort chosen. An entry
    already taken over can be chosen there directly."""
    client, _ = katalog
    client.post("/katalog/laden")
    weiter = "/rollen/neu?location_id=1"
    kodiert = "/rollen/neu%3Flocation_id%3D1"

    formular = client.get("/sorten/neu", params={"weiter": weiter}, headers=HTML).text
    assert f'href="/katalog?weiter={kodiert}"' in formular

    seite = client.get(f"/katalog?hersteller=Testhersteller&weiter={kodiert}", headers=HTML).text
    assert f'name="weiter" value="{weiter}"' in seite  # kept when filtering again
    assert f'href="/sorten/neu?weiter={kodiert}">' in seite  # the way back
    assert f'href="/sorten/neu?katalog_id=k2&amp;weiter={kodiert}"' in seite

    uebernahme = client.get(f"/sorten/neu?katalog_id=k2&weiter={kodiert}", headers=HTML).text
    assert 'value="Himmelblau"' in uebernahme and f'name="weiter" value="{weiter}"' in uebernahme
    antwort = client.post(
        "/sorten/neu",
        data={"manufacturer_id": "1", "name": "PLA", "color_name": "Himmelblau", "color_hex": "#3a86ff",
              "color_hex_bestaetigt": "on", "material_id": "1", "katalog_id": "k2", "weiter": weiter},
    )
    assert antwort.headers["location"] == "/rollen/neu?location_id=1&product_id=3"

    # Now already created: chosen directly instead of only being shown.
    seite = client.get(f"/katalog?hersteller=Testhersteller&weiter={kodiert}", headers=HTML).text
    assert 'href="/rollen/neu?location_id=1&amp;product_id=3">Bereits angelegt – auswählen' in seite
    # Without the way from "Rolle erfassen" nothing changes.
    ohne = client.get("/katalog?hersteller=Testhersteller", headers=HTML).text
    assert 'href="/sorten/3">Bereits angelegt ansehen' in ohne and 'name="weiter"' not in ohne
    assert "Bereits angelegt – auswählen" not in client.get(
        "/katalog?hersteller=Testhersteller&weiter=https://example.com", headers=HTML).text


def test_katalog_aus_laedt_nichts_aus_dem_internet(katalog):
    client, aufrufe = katalog
    module_schalten(client, aus=("katalog",))

    assert client.get("/katalog", headers=HTML).status_code == 403
    assert client.post("/katalog/laden", headers=HTML).status_code == 403
    assert client.get("/api/katalog-farben?manufacturer_id=1").status_code == 403
    assert client.get("/hersteller/katalog-vorschlaege", headers=HTML).status_code == 403

    # Pages of the core that offer catalogue suggestions work without them.
    for adresse in ["/hersteller", "/materialien", "/sorten/neu", "/sorten/1/bearbeiten"]:
        assert client.get(adresse, headers=HTML).status_code == 200
    formular = client.get("/sorten/neu?katalog_id=k1", headers=HTML).text
    assert "Katalog ist deaktiviert" in formular and 'value="Signalrot"' not in formular

    # Even a form sent directly with a catalogue number does not make the
    # app load the list (found in the review of 2026-11-27).
    antwort = client.post(
        "/sorten/neu",
        data={"manufacturer_id": "1", "name": "PLA", "color_name": "Direkt", "material_id": "1", "katalog_id": "k1"},
    )
    assert antwort.status_code == 303
    assert aufrufe == []


class _WikipediaAntwort:
    """Stands in for the answer of de.wikipedia.org."""

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self) -> bytes:
        return (
            b'{"extract": "Polylactide sind synthetische Polymere.", '
            b'"content_urls": {"desktop": {"page": "https://de.wikipedia.org/wiki/Polylactide"}}}'
        )


def test_wikipedia_vorschlag_gehoert_zum_katalog(katalog, monkeypatch):
    client, _ = katalog
    import urllib.request

    abrufe: list[str] = []

    def wikipedia(anfrage, timeout=None):
        abrufe.append(anfrage.full_url)
        return _WikipediaAntwort()

    # Catalogue on: the button is offered, a known base material gets a suggestion.
    assert 'id="wiki-suggest-button"' in client.get("/materialien/1/bearbeiten", headers=HTML).text
    # Without a connection the answer is "no suggestion", not an error.
    assert client.get("/api/material-beschreibung?name=PLA").json() == {"description": None, "source_url": None}
    monkeypatch.setattr(urllib.request, "urlopen", wikipedia)
    antwort = client.get("/api/material-beschreibung?name=PLA").json()
    assert antwort["description"].startswith("Polylactide") and "wikipedia.org" in antwort["source_url"]
    assert len(abrufe) == 1 and abrufe[0].startswith("https://de.wikipedia.org/")
    # A name that is not in the fixed list is never looked up.
    assert client.get("/api/material-beschreibung?name=Zauberfaden").json()["description"] is None
    assert len(abrufe) == 1

    # Catalogue off: no button, the address is blocked, nothing is fetched.
    module_schalten(client, aus=("katalog",))
    formular = client.get("/materialien/1/bearbeiten", headers=HTML)
    assert formular.status_code == 200 and 'id="wiki-suggest-button"' not in formular.text
    assert client.get("/api/material-beschreibung?name=PLA").status_code == 403
    assert len(abrufe) == 1


def test_katalog_auf_englisch(katalog):
    """Step 3 of the languages (E-221): the pages of the module, texts from
    the text files of the module."""
    client, _ = katalog
    englisch = {**HTML, "cookie": "sprache=en"}

    laden = client.get("/katalog", headers=englisch).text
    assert "⟦" not in laden
    for text in ["<h1>Catalog</h1>", "Loading the catalog …", "is there at once for", '"nicht_erreichbar": "SpoolmanDB cannot be reached']:
        assert text in laden, text
    client.post("/katalog/laden")

    seite = client.get("/katalog?hersteller=Testhersteller", headers=englisch).text
    assert "⟦" not in seite
    for text in ["2 entries.", "Take over", "Reset selection", 'data-label="Weight"', "1.75 mm", '"von": "{sichtbar} of {gesamt} entries."']:
        assert text in seite, text
    assert "2 Einträge." in client.get("/katalog?hersteller=Testhersteller", headers=HTML).text
    eine = client.get("/katalog?hersteller=Anderer+Hersteller", headers=englisch).text
    assert "1 entry." in eine and "Signalrot" not in eine

    # the outdated remark that taking over "follows later" is gone (O-70)
    assert "folgt in einem späteren Schritt" not in client.get("/katalog", headers=HTML).text

    hersteller = client.get("/hersteller/katalog-vorschlaege", headers=englisch).text
    assert "Take over from the catalog" in hersteller and 'aria-label="Create manufacturer from the catalog"' in hersteller
    material = client.get("/materialien/katalog-vorschlaege", headers=englisch).text
    assert "– a base material of its own –" in material and "Create by hand" in material and "⟦" not in material
