"""Languages of the user interface (E-52, E-221).

Three promises are held here:
- every language has the texts it needs, with the same placeholders;
- every key that is used exists, and no text file carries dead entries;
- no template contains fixed text any more. Until all pages are converted,
  tests/noch_feste_texte.json lists per template how many fixed texts are
  left - a number may only go down, a converted template never back up.

    .venv\\Scripts\\python -m pytest tests/test_sprache.py --ausgangsstand-schreiben

rewrites that list after converting a page (look at the diff).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from seiten import HTML, beispieldaten, module_schalten

PROJEKT = Path(__file__).resolve().parent.parent
APP = PROJEKT / "app"
LISTE = Path(__file__).resolve().parent / "noch_feste_texte.json"

BUCHSTABEN = r"A-Za-zÄÖÜäöüß"
WORT = rf"[{BUCHSTABEN}]{{2,}}"
# A word that stands free: not part of a key, a file name, a path or a class
# name ("rolle.titel", "base.html", "stock-table"). A full stop only makes
# it a part of something when a letter follows - "importiert." is a word.
FREIES_WORT = rf"(?<![{BUCHSTABEN}\-_./=#\[]){WORT}(?![{BUCHSTABEN}\-_/=\]]|\.[{BUCHSTABEN}])"


def feste_texte(vorlage: str) -> list[str]:
    """Texts written directly into a template instead of coming from a text
    file: visible text, texts in attributes read to users, and texts inside
    scripts. A rough but stable measure - good enough to see a number shrink
    and to notice a new one."""
    text = re.sub(r"\{#.*?#\}", " ", vorlage, flags=re.S)
    funde: list[str] = []

    def ohne_jinja(stueck: str) -> str:
        return re.sub(r"\{\{.*?\}\}|\{%.*?%\}", " ", stueck, flags=re.S)

    def liest_sich_wie_text(inhalt: str) -> bool:
        """A string literal that is a sentence or a label - not a key, a
        selector, an address or a piece of markup."""
        if re.search(r"[=/\[\]<>]", inhalt) or re.match(r"[#.][a-z]", inhalt):
            return False  # selectors, cookie strings, addresses, markup
        woerter = re.findall(FREIES_WORT, inhalt)
        return len(woerter) >= 2 or bool(re.search(r"[ÄÖÜäöüß]", inhalt))

    zeichenkette = r"""(["'])((?:(?!\1)[^\\\n]|\\.)*)\1"""

    # Template expressions: a text handed over as a string, like
    # zurueck("/x", "Stammdaten") or {{ "Aktiv" if x else "Aus" }}. Also a
    # single capitalized word counts here - keys, values and class names
    # are written in lower case.
    for ausdruck in re.findall(r"\{\{.*?\}\}|\{%.*?%\}", text, flags=re.S):
        for _, inhalt in re.findall(zeichenkette, ausdruck):
            if liest_sich_wie_text(inhalt) or re.fullmatch(r"[A-ZÄÖÜ][a-zäöüß]{3,}", inhalt.strip()):
                funde.append(inhalt.strip())

    # Scripts: string literals that read like a sentence or a label.
    for skript in re.findall(r"<script\b[^>]*>(.*?)</script>", text, flags=re.S):
        skript = re.sub(r"^\s*//.*$", " ", ohne_jinja(skript), flags=re.M)
        for _, inhalt in re.findall(zeichenkette, skript):
            if liest_sich_wie_text(inhalt):
                funde.append(inhalt.strip())
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", text, flags=re.S)

    # Attributes whose text reaches the user.
    # (data-label: the caption of a value when a table row is shown as a card)
    for attribut in re.findall(r'\b(?:aria-label|title|placeholder|alt|data-label)="([^"]*)"', text):
        if re.search(WORT, ohne_jinja(attribut)):
            funde.append(attribut.strip())
    # Visible text between tags.
    sichtbar = re.sub(r"<[^>]+>", "\n", ohne_jinja(text))
    for zeile in sichtbar.split("\n"):
        if re.search(WORT, zeile):
            funde.append(zeile.strip())
    return funde


def stand_der_vorlagen() -> dict[str, int]:
    stand = {}
    for datei in sorted((APP / "templates").glob("*.html")):
        anzahl = len(feste_texte(datei.read_text(encoding="utf-8")))
        if anzahl:
            stand[datei.name] = anzahl
    return stand


def benutzte_schluessel() -> set[str]:
    """Keys the app asks for: t("...") in templates and Python code, plus
    the texts every module must bring along."""
    from app.modules import MODULE

    schluessel = set()
    dateien = list(APP.rglob("*.html")) + list(APP.rglob("*.py"))
    for datei in dateien:
        quelltext = datei.read_text(encoding="utf-8")
        # a key always has a section: "section.entry"
        # (th: the same for a sentence with markup inside; tk: a key that
        # Python code keeps in a list and translates later)
        schluessel |= set(re.findall(r'\bt[hk]?\(\s*"([a-z0-9_]+\.[a-z0-9_.]+)"', quelltext))
        # texts with a number, tn("key", n), use the two entries below the key
        for zaehl in re.findall(r'\btn\(\s*"([a-z0-9_]+\.[a-z0-9_.]+)"', quelltext):
            schluessel |= {f"{zaehl}.eins", f"{zaehl}.viele"}
    for modul in MODULE:
        schluessel |= set(modul.noetige_texte())
    return schluessel


def platzhalter(text: str) -> set[str]:
    return set(re.findall(r"\{([a-z_]+)\}", text))


# --- the check checks itself --------------------------------------------


def test_erkennung_fester_texte():
    assert feste_texte('<h1>{{ t("seite.titel") }}</h1><p>{{ t("a.b", n=3) }} →</p>') == []
    assert feste_texte('<button title="{{ t("x.y") }}" aria-label="{{ t("x.z") }}">💾</button>') == []
    assert feste_texte("<h1>Fester Titel</h1>") == ["Fester Titel"]
    assert feste_texte('<input placeholder="z. B. Werkstatt">') == ["z. B. Werkstatt"]
    assert feste_texte('<script>status.textContent = "Noch nicht gespeichert.";</script>') == ["Noch nicht gespeichert."]
    # technical strings in scripts are not texts for users
    assert feste_texte('<script>a.setAttribute("aria-label", TEXTE.x); fetch("/hilfe/stand"); b = "nicht-bereit";</script>') == []
    assert feste_texte('<script>var z = document.querySelectorAll("#liste-form .stock-table tbody tr");</script>') == []
    assert feste_texte('<script>var T = {{ {"a": t("x.y")} | tojson }};</script>') == []
    assert feste_texte("{# Kommentar mit Worten #}<p>{{ wert }}</p>") == []
    # a text handed over as a string inside a template expression
    assert feste_texte('{{ zurueck("/einstellungen", "Stammdaten") }}') == ["Stammdaten"]
    assert feste_texte('<span>{{ "Aktiv – mit Konto" if an else "Aus" }}</span>') == ["Aktiv – mit Konto"]
    assert feste_texte('{% call schritt(1, erledigt.x, "Standort anlegen") %}{% endcall %}') == ["Standort anlegen"]
    # ... but not keys, file names, values, formats and class names
    assert feste_texte('{% from "_macros.html" import zurueck with context %}{{ zurueck("/x", t("menue.hilfe")) }}') == []
    assert feste_texte("""<td class="{{ 'warning' if x }}" {{ "selected" if y }}>{{ d.strftime('%d.%m.%Y %H:%M') }}</td>""") == []
    assert feste_texte('{{ th("a.b", link=verweis("/lager", t("c.d"), neuer_tab=true)) }}') == []


# --- text files ---------------------------------------------------------------


def test_sprachdateien_passen_zusammen(neue_installation):
    neue_installation()
    from app.core.sprache import KATALOGE, SPRACHEN, STANDARD
    from app.modules import MODULE

    deutsch = KATALOGE[STANDARD]
    assert deutsch, "die deutsche Sprachdatei ist leer"
    for modul in MODULE:
        for schluessel in modul.noetige_texte():
            assert schluessel in deutsch, f"Modul {modul.key}: Text {schluessel} fehlt"

    for code in SPRACHEN:
        texte = KATALOGE[code]
        unbekannt = sorted(set(texte) - set(deutsch))
        assert not unbekannt, f"{code}: Einträge, die es auf Deutsch nicht gibt: {unbekannt}"
        for schluessel, text in texte.items():
            assert text.strip(), f"{code}: {schluessel} ist leer"
            assert platzhalter(text) == platzhalter(deutsch[schluessel]), (
                f"{code}: {schluessel} hat andere Platzhalter als der deutsche Text"
            )

    # English is translated along with every page that is converted.
    fehlt = sorted(set(deutsch) - set(KATALOGE["en"]))
    assert not fehlt, f"Englisch fehlt: {fehlt}"
    # Simplified German is written in a step of its own (E-221); until then
    # it may be incomplete, but never contain anything unknown (see above).


def test_benutzte_schluessel_gibt_es_und_keine_toten(neue_installation):
    neue_installation()
    from app.core.sprache import KATALOGE, STANDARD

    deutsch = set(KATALOGE[STANDARD])
    benutzt = benutzte_schluessel()
    assert not sorted(benutzt - deutsch), f"benutzt, aber in keiner Sprachdatei: {sorted(benutzt - deutsch)}"
    assert not sorted(deutsch - benutzt), f"in der Sprachdatei, aber nirgends benutzt: {sorted(deutsch - benutzt)}"


def test_keine_neuen_festen_texte(request):
    stand = stand_der_vorlagen()
    if request.config.getoption("--ausgangsstand-schreiben"):
        LISTE.write_text(json.dumps(stand, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        pytest.skip(f"Liste neu geschrieben: {len(stand)} Vorlagen mit {sum(stand.values())} festen Texten.")
    bekannt = json.loads(LISTE.read_text(encoding="utf-8")) if LISTE.exists() else {}
    mehr = {n: (bekannt.get(n, 0), a) for n, a in stand.items() if a > bekannt.get(n, 0)}
    weniger = {n: (a, stand.get(n, 0)) for n, a in bekannt.items() if stand.get(n, 0) < a}
    meldung = []
    if mehr:
        meldung.append("Neuer fester Text (Texte gehören in die Sprachdateien, E-52):")
        meldung += [f"  {name}: vorher {alt}, jetzt {neu}" for name, (alt, neu) in sorted(mehr.items())]
    if weniger:
        meldung.append("Umgestellt – Liste mit --ausgangsstand-schreiben neu schreiben:")
        meldung += [f"  {name}: vorher {alt}, jetzt {neu}" for name, (alt, neu) in sorted(weniger.items())]
    assert not meldung, "\n" + "\n".join(meldung)


def test_umstellung_abgeschlossen_stimmt_mit_der_liste():
    from app.core.sprache import UMSTELLUNG_ABGESCHLOSSEN

    assert UMSTELLUNG_ABGESCHLOSSEN == (not stand_der_vorlagen())


def test_musterseiten_sind_frei_von_festem_text():
    """Header, menu and the module page are the pattern (E-221)."""
    for name in ("base.html", "einstellungen_module.html"):
        funde = feste_texte((APP / "templates" / name).read_text(encoding="utf-8"))
        assert funde == [], f"{name}: {funde}"


# --- which language a request gets ---------------------------------------------


def test_sprachwahl_cookie_browser_rueckfall(neue_installation):
    client = neue_installation()

    def seite(**kopf) -> tuple[str, str]:
        antwort = client.get("/einstellungen/module", headers={**HTML, **kopf})
        return (
            re.search(r'<html lang="([a-z-]+)"', antwort.text).group(1),
            re.search(r"<h1>(.*?)</h1>", antwort.text).group(1),
        )

    assert seite() == ("de", "Module")
    assert seite(**{"accept-language": "en-US,en;q=0.9,de;q=0.8"}) == ("en", "Modules")
    assert seite(**{"accept-language": "fr-FR,fr;q=0.9"}) == ("de", "Module")  # unknown: German
    assert seite(**{"accept-language": "fr,en;q=0.5"}) == ("en", "Modules")
    # The own choice wins over the browser.
    assert seite(cookie="sprache=de", **{"accept-language": "en"}) == ("de", "Module")
    assert seite(cookie="sprache=en", **{"accept-language": "de"}) == ("en", "Modules")
    # Simplified German has no texts yet: everything in German, read as German.
    assert seite(cookie="sprache=de-leicht") == ("de", "Module")
    # Nonsense in the cookie is ignored.
    assert seite(cookie="sprache=klingonisch", **{"accept-language": "en"}) == ("en", "Modules")


def test_musterseiten_auf_englisch(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    englisch = {**HTML, "cookie": "sprache=en"}
    seite = client.get("/einstellungen/module", headers=englisch).text
    assert "⟦" not in seite  # no key without a text
    for text in ["Label printing", "Mail inbox", "Accesses the internet:", "Needs:", "Connectors", "Save modules"]:
        assert text in seite, text
    menue = re.search(r"<nav>(.*?)</nav>", seite, flags=re.S).group(1)
    for text in ["Stock", "Rolls", "Goods received", "Labels", 'aria-label="Help"', 'aria-label="Settings"']:
        assert text in menue, text
    assert "Catalog" not in menue  # reached via "Goods received" (E-243)
    # Texts handed to the scripts of the header are in English too.
    assert "NFC: not available" in seite and "NFC: nicht verfügbar" not in seite
    # Own data is never translated.
    assert "Testhersteller" in client.get("/hersteller", headers=englisch).text

    # A module that is off answers in the language of the request, also to scripts.
    module_schalten(client, aus=("katalog",))
    antwort = client.get("/katalog", headers=englisch)
    assert antwort.status_code == 403
    assert "Module switched off" in antwort.text and "The module “Catalog” is switched off." in antwort.text
    assert client.get("/katalog", headers={"cookie": "sprache=en"}).json()["detail"] == "The module “Catalog” is switched off."
    assert client.get("/katalog").json()["detail"] == "Das Modul „Katalog“ ist ausgeschaltet."


def test_sprachwahl_steht_in_den_geraete_einstellungen(neue_installation):
    client = neue_installation()
    seite = client.get("/einstellungen/darstellung", headers=HTML).text
    auswahl = re.search(r'<select id="sprache-select"[^>]*>(.*?)</select>', seite, flags=re.S).group(1)
    assert re.findall(r'<option value="([a-z-]*)"', auswahl) == ["", "de", "en", "de-leicht"]
    # English is complete since no page contains fixed text any more (E-245);
    # Leichte Sprache has only the help so far (E-306) and says so.
    assert ">Deutsch<" in auswahl and ">English<" in auswahl
    assert "Leichte Sprache (noch unvollständig)" in auswahl
    assert 'value="" selected' in auswahl  # nothing chosen yet: automatic
    gewaehlt = client.get("/einstellungen/darstellung", headers={**HTML, "cookie": "sprache=en"}).text
    assert re.search(r'<option value="en" lang="en" selected>', gewaehlt)
    assert "Leichte Sprache (not complete yet)" in gewaehlt and "English (not complete yet)" not in gewaehlt


def test_fehlender_text_bricht_keine_seite(neue_installation):
    neue_installation()
    from app.core.sprache import uebersetze

    assert uebersetze("en", "gibt.es.nicht") == "⟦gibt.es.nicht⟧"
    assert uebersetze("de-leicht", "menue.bestand") == "Bestand"  # falls back to German
    assert uebersetze("en", "fehler.modul_aus", name="NFC") == "The module “NFC” is switched off."


def test_bestand_auf_englisch(neue_installation):
    """Part A of step 2: stock overview, summary and error page."""
    client = neue_installation()
    beispieldaten(client)
    englisch = {**HTML, "cookie": "sprache=en"}

    seite = client.get("/?location_id=1", headers=englisch).text
    assert "⟦" not in seite
    for text in ["<h1>Stock</h1>", "All filaments", "New filament", "Add roll", "⚠ below minimum stock",
                 'aria-label="Minimum stock"', 'data-label="Filament"', "Manufacturer: all"]:
        assert text in seite, text
    assert "Signalrot" in seite and "Testhersteller" in seite  # own data stays as entered

    zusammenfassung = client.get("/bestand-zusammenfassung?location_id=1", headers=englisch).text
    assert "Total: 2 rolls" in zusammenfassung and "By material" in zusammenfassung
    # the sentence with a link inside is put together correctly
    assert 'the normal <a href="/">stock overview</a> deliberately' in zusammenfassung
    deutsch = client.get("/bestand-zusammenfassung?location_id=1", headers=HTML).text
    assert "Gesamt: 2 Rollen" in deutsch and 'die normale <a href="/">Bestandsübersicht</a> zeigt' in deutsch

    # one roll: singular
    client.post("/rollen/2/verbraucht")
    assert "Total: 1 roll<" in client.get("/bestand-zusammenfassung?location_id=1", headers=englisch).text
    assert "Gesamt: 1 Rolle<" in client.get("/bestand-zusammenfassung?location_id=1", headers=HTML).text

    fehler = client.get("/rollen/99999", headers=englisch).text
    assert "Go to the stock overview" in fehler and "class=\"zurueck-link\"" in fehler  # way back at the top (E-277)


def test_sorten_und_rollen_auf_englisch(neue_installation):
    """Part B of step 2: the pages around filaments and rolls."""
    client = neue_installation()
    beispieldaten(client)
    englisch = {**HTML, "cookie": "sprache=en"}

    def seite(adresse: str, kopf: dict = englisch) -> str:
        text = client.get(adresse, headers=kopf).text
        assert "⟦" not in text, adresse  # no key without a text
        return text

    sorten = seite("/sorten")
    for text in ["<title>Filaments –", "New filament", 'aria-label="Delete filament “Testhersteller PLA Basic, Signalrot”"']:
        assert text in sorten, text
    # the question before deleting is in the language of the page, quotes included
    assert 'data-rueckfrage="Really delete “Testhersteller PLA Basic, Signalrot”?"' in sorten
    assert 'data-rueckfrage="„Testhersteller PLA Basic, Signalrot“ wirklich löschen?"' in seite("/sorten", HTML)

    sorte = seite("/sorten/1")
    for text in ["Edit filament", "· 1.75 mm · 1000", "Technical details", ">packed<", ">in use<", ">Spool<",
                 # states of a row are symbols with a name (E-260)
                 'role="img" aria-label="Label pending" title="Label pending"', 'aria-label="Tag missing"',
                 'aria-label="Tag testtag01"']:
        assert text in sorte, text
    assert "<details" in sorte and "sorte.open" not in sorte

    rolle = seite("/rollen/3")
    for text in ["<title>Roll #3 –", '<div class="roll-nummer">Roll #3</div>', "Tag testtag01, assigned since", "Write tag again",
                 ">Unpack<", 'aria-label="Delete roll #3"', "Added: ", "Really delete roll #3?"]:
        assert text in rolle, text
    # the messages of the script are handed over in the language of the page
    assert '"tag_gehoert_schon": "This tag already belongs to roll #{nummer} ({sorte}).' in rolle
    assert "Bitte den Tag" not in rolle
    assert '"tag_beschrieben": "Tag beschrieben."' in seite("/rollen/3", HTML)
    assert ">used up<" in seite("/rollen/1") and ">verbraucht<" in seite("/rollen/1", HTML)

    neu = seite("/rollen/neu")
    for text in ["<h1>Add roll</h1>", "Quantity", "– please choose –"]:
        assert text in neu, text
    erfasst = seite("/rollen/erfasst?ids=1,2,3")
    assert "<h1>3 new rolls created</h1>" in erfasst
    assert "<h1>1 new roll created</h1>" in seite("/rollen/erfasst?ids=1")
    assert "<h1>1 neue Rolle angelegt</h1>" in seite("/rollen/erfasst?ids=1", HTML)

    formular = seite("/sorten/neu")
    for text in ["<h1>New filament</h1>", ">Create filament</button>", "Search the catalog", "Color (name)", "Print parameters (optional)"]:
        assert text in formular, text
    bearbeiten = seite("/sorten/1/bearbeiten")
    assert "<h1>Edit filament</h1>" in bearbeiten and ">Save</button>" in bearbeiten
    assert "<h1>Sorte bearbeiten</h1>" in seite("/sorten/1/bearbeiten", HTML)


def test_satz_mit_verweis_laesst_kein_fremdes_markup_durch(neue_installation):
    """th(): the link handed in stays a link, every other value is escaped -
    a name from the catalog or a mail must never become markup."""
    neue_installation()
    from markupsafe import Markup
    from starlette.requests import Request

    from app.core.sprache import vorlagen_kontext

    def th_fuer(sprache: str):
        kopf = [(b"cookie", f"sprache={sprache}".encode())]
        return vorlagen_kontext(Request({"type": "http", "headers": kopf}))["th"]

    verweis = Markup('<a href="/hersteller">anlegen</a>')
    satz = th_fuer("de")("sorte_form.hersteller_fehlt", name="<script>alert(1)</script>", link=verweis)
    assert '<a href="/hersteller">anlegen</a>' in satz
    assert "<script>" not in satz and "&lt;script&gt;alert(1)&lt;/script&gt;" in satz
    assert "The manufacturer “A &amp; B”" in th_fuer("en")("sorte_form.hersteller_fehlt", name="A & B", link=verweis)
    # a plain string as link is not trusted either
    assert "&lt;a href" in th_fuer("de")("sorte_form.kein_hersteller", link='<a href="x">y</a>')
    assert th_fuer("de")("gibt.es.nicht") == "⟦gibt.es.nicht⟧"


def test_stammdaten_auf_englisch(neue_installation):
    """Part C of step 2: locations, storage, manufacturers, materials, spool types."""
    client = neue_installation()
    beispieldaten(client)
    englisch = {**HTML, "cookie": "sprache=en"}

    def seite(adresse: str, kopf: dict = englisch) -> str:
        text = client.get(adresse, headers=kopf).text
        assert "⟦" not in text, adresse
        return text

    erwartet = {
        "/standorte": ["<h1>Locations</h1>", "← Master data", 'aria-label="Delete location “Werkstatt”"', 'aria-label="Create location"'],
        "/lager": ["<h1>Storage</h1>", "Storage switched on", "(default)", 'aria-label="Set “Kiste 2” as default"',
                   'aria-label="Create storage at “Werkstatt”"'],
        "/hersteller": ["<h1>Manufacturers</h1>", "Existing manufacturers", 'aria-label="Delete manufacturer “Testhersteller”"'],
        "/materialien": ["<h1>Materials</h1>", "Variant of a base material", "Based on", 'aria-label="Edit material “PLA Silk+”"'],
        "/materialien/1/bearbeiten": ["<h1>Edit material</h1>", "– none, is a base material itself –", "Source (link)",
                                      '"kein_vorschlag": "No suggestion found. Please enter it by hand."'],
        "/spulentypen": ["<h1>Spool types</h1>", "Empty weight (g)", 'aria-label="Edit spool type “Kunststoff grau”"'],
        "/spulentypen/1/bearbeiten": ["<h1>Edit spool type</h1>", "Outer diameter (mm)", ">Save</button>"],
    }
    for adresse, texte in erwartet.items():
        inhalt = seite(adresse)
        for text in texte:
            assert text in inhalt, f"{adresse}: {text}"

    # without a location the storage page says what is needed, with a link
    leer = neue_installation()
    assert 'at least one <a href="/standorte">Location</a>.' in leer.get("/lager", headers=englisch).text
    assert 'mindestens einen <a href="/standorte">Standort</a>.' in leer.get("/lager", headers=HTML).text


def test_einstellungen_und_hilfe_auf_englisch(neue_installation):
    """Part D of step 2: settings overview, master data, device, backup, help."""
    client = neue_installation()
    englisch = {**HTML, "cookie": "sprache=en"}

    def seite(adresse: str, kopf: dict = englisch) -> str:
        text = client.get(adresse, headers=kopf).text
        assert "⟦" not in text, adresse
        return text

    # fresh installation: nothing done yet, the list is open
    hilfe = seite("/hilfe")
    for text in ["<h1>Help</h1>", "First steps (0 of 5)", "0 of 5 done", "<strong>Create a location</strong>", "– open",
                 'New here? The chapter <a href="/hilfe/ueberblick">Overview</a> explains',
                 'Under <a href="/einstellungen/vorbelegung">Settings → Defaults</a> you choose',
                 "applies <strong>per browser</strong>: on your smartphone", '"Not set on this device yet."']:
        assert text in hilfe, text
    assert re.search(r'<details id="erste-schritte"[^>]* open>', hilfe)
    deutsch = seite("/hilfe", HTML)
    assert "Erste Schritte (0 von 5)" in deutsch and "gilt <strong>je Browser</strong>: Auf dem Smartphone" in deutsch

    # the link to a module is only there while the module is on (E-103)
    verweis = '<a href="/wareneingang">Goods received</a> – read in orders'
    assert verweis in hilfe
    module_schalten(client, aus=("konnektoren",))
    assert verweis not in seite("/hilfe")
    module_schalten(client)

    beispieldaten(client)
    fertig = seite("/hilfe")
    assert "First steps – all done ✓" in fertig and "All done – the basics are in place." in fertig
    assert "<strong>Create a location</strong>" in fertig and "– done" in fertig
    assert not re.search(r'<details id="erste-schritte"[^>]* open>', fertig)

    erwartet = {
        "/einstellungen": ["<h1>Settings</h1>", "On this device", "For all devices", "<strong>Display</strong>", "<strong>Defaults</strong>",
                           "<strong>Master data</strong>", "<strong>Backup</strong>", "Off – everyone has access",
                           '"Default location here: {name}"', '"Not set up yet"'],
        "/einstellungen/stammdaten": ["<h1>Master data</h1>", "← Settings", "<strong>Manufacturers</strong>",
                                      "<strong>Spool types</strong>", "The list of filaments"],
        "/einstellungen/darstellung": ["<h1>Display</h1>", "<strong>Acts at once, only in this browser.</strong>",
                                       ">Very large<", ">Dark, high contrast<", '"uebernommen": "Applied '],
        "/einstellungen/vorbelegung": ["<h1>Defaults</h1>", "<strong>Only in this browser.</strong> Everything on this page",
                                       "Default location", '"gespeichert": "Saved '],
        "/einstellungen/datensicherung": ["<h1>Backup</h1>", "Export now", "Backup file"],
        "/hilfe/ueberblick": ["← Help", " – Help – Filament Depot</title>"],
    }
    for adresse, texte in erwartet.items():
        inhalt = seite(adresse)
        for text in texte:
            assert text in inhalt, f"{adresse}: {text}"


def test_nfc_helfer_und_etiketten_auf_englisch(neue_installation):
    """Step 3, part A: pages of the modules NFC and label printing."""
    client = neue_installation()
    beispieldaten(client)
    englisch = {**HTML, "cookie": "sprache=en"}

    helfer = client.get("/einstellungen/nfc-pc-helfer", headers=englisch).text
    assert "⟦" not in helfer
    for text in ["<h1>USB NFC reader on the PC</h1>", "← Settings", "Status on this device", "Requirements",
                 '"kein_leser": "Set up and running, but no reader is connected at the moment."',
                 'needs no internet connection. The source is also in the repository (<code>nfc-pc-helfer/README.md</code>).']:
        assert text in helfer, text
    # either the download or the note that it is missing - both with their markup intact
    assert ("<strong>only then</strong> does it set itself up" in helfer
            or "without the file <code>nfc-pc-helfer/nfc-pc-helfer.exe</code>." in helfer)
    deutsch = client.get("/einstellungen/nfc-pc-helfer", headers=HTML).text
    assert "richtet das für sich ein.</p>" in deutsch and "<h1>USB-NFC-Leser am PC</h1>" in deutsch
    assert "← USB NFC reader on the PC" in client.get("/einstellungen/nfc-pc-helfer/anleitung", headers=englisch).text

    etiketten = client.get("/etiketten", headers=englisch).text
    assert "⟦" not in etiketten
    for text in ["<h1>Labels &amp; tags</h1>", "Without NFC tag", "Export as CSV", "Mark selected as printed",
                 'aria-label="Select roll #', "Open roll",
                 # states of a row are symbols with a name (E-260)
                 'role="img" aria-label="Tag missing" title="Tag missing"', 'aria-label="Tag assigned"',
                 'aria-label="Label pending"', 'aria-label="Spool"', '<span class="sr-only">Refill</span>']:
        assert text in etiketten, text
    assert "<h1>Etiketten &amp; Tags</h1>" in client.get("/etiketten", headers=HTML).text
    module_schalten(client, aus=("nfc",))
    assert "<h1>Labels</h1>" in client.get("/etiketten", headers=englisch).text


# --- texts in the Python code (step 4) -------------------------------------------

PYTHON_LISTE = Path(__file__).resolve().parent / "noch_feste_texte_python.json"


def feste_texte_python(quelltext: str) -> list[str]:
    """String literals in Python code that read like a text for users:
    two or more words, or an umlaut. Docstrings, type annotations written
    as strings and SQL do not count. Like feste_texte a rough measure - it
    shows that the number does not grow."""
    import ast

    baum = ast.parse(quelltext)
    docstrings = set()
    for knoten in ast.walk(baum):
        if isinstance(knoten, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and knoten.body:
            erster = knoten.body[0]
            if isinstance(erster, ast.Expr) and isinstance(erster.value, ast.Constant):
                docstrings.add(id(erster.value))
    funde = []
    for knoten in ast.walk(baum):
        if not (isinstance(knoten, ast.Constant) and isinstance(knoten.value, str)) or id(knoten) in docstrings:
            continue
        inhalt = knoten.value
        if re.fullmatch(r"\w+ \| None", inhalt) or re.match(r"\s*[A-Z]{4,}\b", inhalt):
            continue  # annotation, SQL
        if re.search(r"[=/\[\]<>]", inhalt) and not re.search(r"[ÄÖÜäöüß]", inhalt):
            continue
        woerter = re.findall(FREIES_WORT, inhalt)
        if len(woerter) >= 2 or re.search(r"[ÄÖÜäöüß]", inhalt):
            funde.append(inhalt.strip())
    return funde


def test_erkennung_fester_texte_im_python_code():
    assert feste_texte_python('def f():\n    """Erklärt, was f tut."""\n    return t("fehler.name_leer")') == []
    assert feste_texte_python('raise HTTPException(status_code=404, detail="Rolle nicht gefunden")') == ["Rolle nicht gefunden"]
    assert feste_texte_python('meldung = f"{anzahl} Zeilen importiert."') == ["Zeilen importiert."]
    assert feste_texte_python('x: "Storage | None" = None\ny = "ALTER TABLE " + name\nz = "/sorten/neu"') == []


def test_keine_neuen_festen_texte_im_python_code(request):
    stand = {}
    for datei in sorted(APP.rglob("*.py")):
        anzahl = len(feste_texte_python(datei.read_text(encoding="utf-8")))
        if anzahl:
            stand[datei.relative_to(APP).as_posix()] = anzahl
    if request.config.getoption("--ausgangsstand-schreiben"):
        PYTHON_LISTE.write_text(json.dumps(stand, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        pytest.skip(f"Liste neu geschrieben: {len(stand)} Dateien mit {sum(stand.values())} festen Texten.")
    bekannt = json.loads(PYTHON_LISTE.read_text(encoding="utf-8")) if PYTHON_LISTE.exists() else {}
    mehr = {n: (bekannt.get(n, 0), a) for n, a in stand.items() if a > bekannt.get(n, 0)}
    weniger = {n: (a, stand.get(n, 0)) for n, a in bekannt.items() if stand.get(n, 0) < a}
    meldung = []
    if mehr:
        meldung.append("Neuer fester Text im Python-Code (Texte gehören in die Sprachdateien, E-52):")
        meldung += [f"  {name}: vorher {alt}, jetzt {neu}" for name, (alt, neu) in sorted(mehr.items())]
    if weniger:
        meldung.append("Umgestellt – Liste mit --ausgangsstand-schreiben neu schreiben:")
        meldung += [f"  {name}: vorher {alt}, jetzt {neu}" for name, (alt, neu) in sorted(weniger.items())]
    assert not meldung, "\n" + "\n".join(meldung)


def test_meldungen_aus_dem_python_code_auf_englisch(neue_installation):
    """Step 4: error messages, answers to scripts, age and dates follow the
    language of the request - and only of that request."""
    from urllib.parse import unquote

    client = neue_installation()
    beispieldaten(client)
    en = {"cookie": "sprache=en"}
    englisch = {**HTML, **en}

    # a refused action explains itself in the language of the request
    doppelt = client.post("/standorte", data={"name": "Werkstatt"}, headers=en)
    assert unquote(doppelt.headers["location"]) == "/standorte?fehler=“Werkstatt” already exists."
    assert unquote(client.post("/standorte", data={"name": "Werkstatt"}).headers["location"]) == "/standorte?fehler=„Werkstatt“ gibt es schon."
    belegt = unquote(client.post("/hersteller/1/loeschen", headers=en).headers["location"])
    assert belegt == "/hersteller?fehler=“Testhersteller” is still used by at least one filament and therefore cannot be deleted."
    assert "is already in use or used up" in unquote(client.post("/rollen/1/loeschen", headers=en).headers["location"])

    # error page and the answer a script gets
    seite = client.get("/rollen/99999", headers=englisch)
    assert seite.status_code == 404 and "<h1>Not found</h1>" in seite.text and "Roll not found" in seite.text
    assert client.get("/rollen/99999", headers=en).json() == {"detail": "Roll not found"}
    assert client.get("/rollen/99999").json() == {"detail": "Rolle nicht gefunden"}
    assert "This page does not exist (any more)." in client.get("/gibt-es-nicht", headers=englisch).text
    assert "Diese Seite gibt es nicht (mehr)." in client.get("/gibt-es-nicht", headers=HTML).text
    eingabe = client.post("/rollen/neu", data={"product_id": "x"}, headers=englisch)
    assert eingabe.status_code == 422 and "<h1>Input not understood</h1>" in eingabe.text
    assert "An entry is missing or has the wrong format:" in eingabe.text and "Please go back" in eingabe.text

    # age and dates
    sorte = client.get("/sorten/1", headers=englisch).text
    assert ">today<" in sorte and ">heute<" in client.get("/sorten/1", headers=HTML).text
    rolle = client.get("/rollen/3", headers=englisch).text
    assert re.search(r"Added: [A-Z][a-z]{2} \d\d, \d{4} \d\d:\d\d", rolle), "date in English"
    assert re.search(r"Aufnahme: \d\d\.\d\d\.\d{4} \d\d:\d\d", client.get("/rollen/3", headers=HTML).text)

    # import: message with a number
    leer = neue_installation()
    antwort = leer.post("/einstellungen/import", files={"datei": ("x.json", b"kein json", "application/json")}, headers=en)
    assert unquote(antwort.headers["location"]).endswith("fehler=The file could not be read – is it a backup from this app?")

    # outside of a request the language is German
    from app.core.sprache import t, tn

    assert t("zeit.heute") == "heute" and tn("zeit.tage", 1) == "1 Tag" and tn("zeit.tage", 3) == "3 Tage"


# --- help in the language of the page (step 5) ------------------------------------


def test_hilfe_kapitel_auf_englisch(neue_installation):
    client = neue_installation()
    englisch = {**HTML, "cookie": "sprache=en"}

    hilfe = client.get("/hilfe", headers=englisch).text
    for titel in ["Overview", "Terms", "Typical workflows", "Settings", "Modules"]:
        assert f">{titel}</a>" in hilfe, titel
    assert ">Begriffe</a>" in client.get("/hilfe", headers=HTML).text

    # the address of a chapter is the same in every language
    kapitel = client.get("/hilfe/begriffe", headers=englisch).text
    assert "<title>Terms – Help – " in kapitel and "<h1>Terms</h1>" in kapitel
    assert "<td>used up</td>" in kapitel and "always counted from the individual rolls" in kapitel
    assert "<h1>Begriffe</h1>" in client.get("/hilfe/begriffe", headers=HTML).text
    # Leichte Sprache (E-306): one sentence per line - a line break in the
    # file is one on the page; normal German stays flowing text.
    leicht = client.get("/hilfe/ueberblick", headers={**HTML, "cookie": "sprache=de-leicht"}).text
    assert "Diese Hilfe ist in Leichter Sprache geschrieben.<br" in leicht
    # The start page of the help is in Leichte Sprache too (Peter,
    # 2026-12-13) - its texts come from the language file, not a chapter.
    start = client.get("/hilfe", headers={**HTML, "cookie": "sprache=de-leicht"}).text
    assert "Bist du neu hier?" in start and "Neu hier? Das Kapitel" not in start
    assert "<br" not in client.get("/hilfe/ueberblick", headers=HTML).text.split('id="inhalt"')[1].split("</main>")[0]
    assert client.get("/hilfe/gibt-es-nicht", headers=englisch).status_code == 404


def test_englische_hilfe_passt_zur_deutschen():
    """Same chapters, same headings structure, same links - a chapter that
    is changed in German must be followed up in English."""
    from app.core.hilfe import HILFE_DIR

    deutsch = sorted(datei.name for datei in (HILFE_DIR / "de").glob("*.md"))
    englisch = sorted(datei.name for datei in (HILFE_DIR / "en").glob("*.md"))
    assert englisch == deutsch

    def geruest(text: str) -> tuple[list[int], list[str], int]:
        ebenen = [len(zeile) - len(zeile.lstrip("#")) for zeile in text.splitlines() if zeile.startswith("#")]
        ziele = sorted(re.findall(r"\]\((/[^)]*)\)", text))
        tabellenzeilen = sum(1 for zeile in text.splitlines() if zeile.startswith("|"))
        return ebenen, ziele, tabellenzeilen

    for name in deutsch:
        de = geruest((HILFE_DIR / "de" / name).read_text(encoding="utf-8"))
        en = geruest((HILFE_DIR / "en" / name).read_text(encoding="utf-8"))
        assert en == de, f"{name}: Überschriften, Verweise oder Tabellen weichen ab"


def test_hilfe_in_leichter_sprache_haelt_die_regeln_ein():
    """E-306: every chapter exists in Leichte Sprache, with the same link
    targets as in German, and keeps the rules that can be checked by
    machine (docs/oberflaeche.md, "Regeln für Leichte Sprache"). Whether
    it is easy to understand stays a matter of reading."""
    from app.core.hilfe import HILFE_DIR

    deutsch = sorted(datei.name for datei in (HILFE_DIR / "de").glob("*.md"))
    leicht = sorted(datei.name for datei in (HILFE_DIR / "de-leicht").glob("*.md"))
    assert leicht == deutsch
    for name in deutsch:
        de = (HILFE_DIR / "de" / name).read_text(encoding="utf-8")
        text = (HILFE_DIR / "de-leicht" / name).read_text(encoding="utf-8")
        ziele = lambda t: set(re.findall(r"\]\((/[^)]*)\)", t))  # noqa: E731
        assert ziele(text) == ziele(de), f"{name}: Verweise weichen ab"
        assert text.splitlines()[0] == de.splitlines()[0], f"{name}: Titel weicht ab"
        assert "Eine Prüf·gruppe hat den Text noch nicht gelesen." in text, name
        # "Tag" sounds like the day in the calendar: explained in every
        # chapter that uses it (Peter, 2026-12-13)
        if re.search(r"\bTags?\b", text):
            assert "Man spricht es so: Täg." in text, f"{name}: Tag nicht erklärt"
        assert not re.search(r"·[A-ZÄÖÜ]", text), f"{name}: nach dem Mediopunkt klein weiter"
        for zeile in text.splitlines():
            assert not zeile.startswith("|"), f"{name}: Tabelle: {zeile}"
            assert not re.search(r"(?<![*\w])\*(?!\*)[^*\n]+(?<!\*)\*(?!\*)|(?<!_)_[^_\n]+_(?!_)", zeile), f"{name}: kursiv: {zeile}"
            assert not re.search(r"\b(z\. ?B\.|ca\.|ggf\.|bzw\.|usw\.|d\. ?h\.)", zeile), f"{name}: Abkürzung: {zeile}"
            assert not re.search(r"[→≥≤⇒]", zeile), f"{name}: Zeichen: {zeile}"
            assert not re.search(r"\b[AEO]-\d+\b", zeile), f"{name}: internes Kürzel: {zeile}"
            # one sentence per line, kept short; a link or a quoted button
            # name may make a line longer
            woerter = len(re.sub(r"\]\([^)]*\)", "]", zeile).split())
            assert woerter <= 22, f"{name}: Zeile zu lang ({woerter} Wörter): {zeile}"
