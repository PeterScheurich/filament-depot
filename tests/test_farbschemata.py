"""Own colour schemes (layout round, part E; E-282): created and kept for
the whole installation, chosen per device; three base colours, the rest
derived and measured."""

from __future__ import annotations

import re

from seiten import HTML, beispieldaten

from app.core import farbschema


def test_ableitung_haelt_die_mindestwerte_ein():
    """Whatever the base colours, the derived ones reach their minimum as
    long as text and background do - also for an accent that is too weak."""
    for bg, text, akzent in [("#1e2a24", "#eaf2ec", "#e0a030"), ("#fffaf0", "#2b2118", "#ffe680"),
                             ("#ffffff", "#000000", "#ffffff"), ("#000000", "#ffffff", "#000000")]:
        variablen = farbschema.ableiten(bg, text, akzent)
        messung = {m["name"]: m for m in farbschema.messungen(variablen)}
        for name in ("text", "nebentext", "knopf_rahmen", "feld_rahmen", "warnung", "erfolg", "fehler"):
            assert messung[name]["reicht"], (bg, name, messung[name]["wert"])
    # warning, success, error: the fixed colours of the light or dark scheme
    assert farbschema.ableiten("#1e2a24", "#eaf2ec", "#e0a030")["--text-warning"] == "#ffcf66"
    assert farbschema.ableiten("#fffaf0", "#2b2118", "#2f6f8f")["--text-warning"] == "#8a6100"
    # the templates are the fixed schemes
    assert farbschema.VORLAGEN["dunkel-kontrast"][0] == "#000000"


def test_schema_anlegen_auswaehlen_bearbeiten_loeschen(neue_installation):
    client = neue_installation()
    beispieldaten(client)  # creates scheme 1 "Werkstatt dunkel"
    # every page carries the rule, built from the derived colours
    seite = client.get("/rollen", headers=HTML).text
    regel = re.search(r'<style id="eigene-schemata-regeln">(.*?)</style>', seite).group(1)
    assert regel.startswith('html[data-theme="eigen-1"]{color-scheme:dark;--bg:#1e2a24;--text-primary:#eaf2ec;')
    # listed on "Darstellung" and offered in the choice
    darstellung = client.get("/einstellungen/darstellung", headers=HTML).text
    assert '<option value="eigen-1">Werkstatt dunkel</option>' in darstellung
    assert "Text auf Hintergrund 13,0:1" in darstellung
    assert 'href="/einstellungen/farbschemata/1/bearbeiten"' in darstellung

    # the form: the preview carries the colours, the table the measurements
    formular = client.get("/einstellungen/farbschemata/1/bearbeiten", headers=HTML).text
    assert "--bg:#1e2a24;" in formular and 'data-paar="text"' in formular and "13,0:1" in formular
    neu = client.get("/einstellungen/farbschemata/neu?vorlage=dunkel", headers=HTML).text
    assert re.search(r'<option value="dunkel" data-farben="#121212 #f2f2f2 #6f93d6" selected>', neu)
    assert '<option value="eigen-1" data-farben="#1e2a24 #eaf2ec #e0a030">Werkstatt dunkel</option>' in neu

    # edit: the name and a colour, codes also without "#" and in capitals
    antwort = client.post("/einstellungen/farbschemata/1/bearbeiten",
                          data={"name": "Werkstatt", "bg": "102030", "text": "#FFFFFF", "akzent": "#e0a030"})
    assert antwort.status_code == 303
    assert '<option value="eigen-1">Werkstatt</option>' in client.get("/einstellungen/darstellung", headers=HTML).text
    assert "--bg:#102030;" in client.get("/", headers=HTML).text

    # delete: gone from every page
    client.post("/einstellungen/farbschemata/1/loeschen")
    assert 'id="eigene-schemata-regeln"' not in client.get("/", headers=HTML).text
    assert "Noch keine eigenen Schemata angelegt." in client.get("/einstellungen/darstellung", headers=HTML).text
    assert client.get("/einstellungen/farbschemata/1/bearbeiten", headers=HTML).status_code == 404


def test_fehler_ergeben_eine_meldung_und_behalten_die_eingabe(neue_installation):
    client = neue_installation()
    beispieldaten(client)

    def anlegen(**felder):
        daten = {"name": "Neu", "bg": "#ffffff", "text": "#1a1a1a", "akzent": "#6389cc", **felder}
        return client.post("/einstellungen/farbschemata", data=daten, headers=HTML)

    for felder, meldung in [
        ({"text": "#bbbbbb"}, "Text auf Hintergrund hat nur 1,9:1"),
        ({"bg": "weiss"}, "Ein Farbcode ist ungültig"),
        ({"name": "  "}, "Der Name darf nicht leer sein."),
        ({"name": "Werkstatt dunkel"}, "„Werkstatt dunkel“ gibt es schon"),
        ({"name": "x" * 61}, "höchstens 60 Zeichen"),
    ]:
        antwort = anlegen(**felder)
        assert antwort.status_code == 400 and meldung in antwort.text, (felder, antwort.text[:300])
        assert 'class="error-hint" role="alert"' in antwort.text
    assert 'value="Neu"' in anlegen(text="#bbbbbb").text  # what was typed stays
    assert client.get("/einstellungen/farbschemata/vorschau?bg=x&text=%23000000&akzent=%23000000").status_code == 400
    vorschau = client.get("/einstellungen/farbschemata/vorschau",
                          params={"bg": "#ffffff", "text": "#bbbbbb", "akzent": "#6389cc"}).json()
    text = next(m for m in vorschau["messungen"] if m["name"] == "text")
    assert (text["reicht"], text["sperrt"], text["wert_text"]) == (False, True, "1,9:1")
    # only one scheme in the end: the one of the example data
    assert client.get("/einstellungen/darstellung", headers=HTML).text.count("farbschemata/") == 3  # edit, delete, new


def test_datensicherung_enthaelt_die_schemata(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    export = client.get("/einstellungen/export").json()
    assert export["color_schemes"][0]["name"] == "Werkstatt dunkel"
