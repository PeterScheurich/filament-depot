"""E-252: one word and one symbol per action.

A symbol button always carries the same word as its tooltip, on every
page: the bin deletes and does nothing else, the plus creates, the disk
saves. And the three actions that all used to be called "Übernehmen" each
have a word of their own.
"""
from __future__ import annotations

import re
import tomllib
from html import unescape
from pathlib import Path

from seiten import HTML, beispieldaten

APP = Path(__file__).resolve().parent.parent / "app"
# A symbol button: its content is the drawn symbol, written as
# {{ symbol("name") }} (E-257, app/core/symbole.py).
SYMBOLKNOPF = re.compile(r'<(?:a|button)\b([^>]*icon-(?:button|nav-link)[^>]*)>\{\{ symbol\("([a-z]+)"\) \}\}</')
JEDER_SYMBOLKNOPF = re.compile(r"<(?:a|button)\b[^>]*icon-(?:button|nav-link)[^>]*>")
TITEL = re.compile(r'title="\{\{ t\("([^"]+)"')

# The word of every symbol. A new symbol is added here - with one word.
WORT_JE_SYMBOL = {
    "loeschen": "allgemein.loeschen",
    "bearbeiten": "allgemein.bearbeiten",
    "speichern": "allgemein.speichern",
    "abbrechen": "allgemein.abbrechen",
    "abmelden": "menue.abmelden",
    "standard": "lager.als_standard_setzen",
    "einstellungen": "menue.einstellungen",
    "hilfe": "menue.hilfe",
}


def test_jedes_symbol_hat_ueberall_dasselbe_wort():
    gefunden = 0
    for vorlage in sorted((APP / "templates").glob("*.html")):
        text = vorlage.read_text(encoding="utf-8")
        # every symbol button shows a drawn symbol - no character of the
        # device font, no word
        assert len(SYMBOLKNOPF.findall(text)) == len(JEDER_SYMBOLKNOPF.findall(text)), vorlage.name
        for eigenschaften, symbol in SYMBOLKNOPF.findall(text):
            titel = TITEL.search(eigenschaften)
            assert symbol in WORT_JE_SYMBOL, f"{vorlage.name}: unknown symbol {symbol!r}"
            assert titel and titel.group(1) == WORT_JE_SYMBOL[symbol], (
                f"{vorlage.name}: {symbol} is called {titel.group(1) if titel else None}, "
                f"everywhere else {WORT_JE_SYMBOL[symbol]}"
            )
            gefunden += 1
        # the edit and delete buttons of list rows are building blocks
        # (O-92): defined once in _macros.html (found above), each call is
        # one more button with the same word
        gefunden += len(re.findall(r"\{\{ knopf_(?:bearbeiten|loeschen)\(", text))
    # guards the search itself (+2 API tokens, E-286; +2 for the two
    # building blocks themselves, O-92)
    assert gefunden == 36


def _alle_texte(sprache: str) -> dict[str, str]:
    """Every text of the app and its modules: "file: key" -> value."""
    texte = {}
    for datei in [APP / "sprachen" / f"{sprache}.toml", *sorted(APP.glob(f"modules/*/sprachen/{sprache}.toml"))]:
        def sammeln(knoten, pfad):
            for name, wert in knoten.items():
                if isinstance(wert, dict):
                    sammeln(wert, f"{pfad}.{name}")
                else:
                    texte[f"{datei.parent.parent.name}{pfad}.{name}"] = wert
        sammeln(tomllib.loads(datei.read_text(encoding="utf-8")), "")
    return texte


def test_uebernehmen_heisst_nur_noch_vorschlag_ins_formular():
    """"Übernehmen" takes a suggestion into a form; nothing is saved by it.
    Creating rolls is "erfassen", reading mails is "einlesen" - in the
    words on the buttons and in the sentences about them."""
    stamm = re.compile(r"bern(ehm|omm|imm|ahm)", re.I)
    wo = {schluessel.split(".")[0] for schluessel, wert in _alle_texte("de").items() if stamm.search(wert)}
    # "app": catalogue suggestions in the forms of the core and a note of a
    # migration; "nfc": the helper program "takes over" reading - no action.
    assert wo == {"app", "katalog", "nfc"}, wo
    englisch = {s.split(".")[0] for s, wert in _alle_texte("en").items() if re.search(r"t[ao]ke[ns]? over", wert, re.I)}
    assert englisch <= {"app", "katalog"}, englisch
    # no second word for the plus or the disk left in the texts
    for sprache in ("de", "en"):
        werte = set(_alle_texte(sprache).values())
        assert not werte & {"Hinzufügen", "Ändern", "Change"}, sprache  # "Add" is "erfassen"


def test_die_drei_woerter_stehen_auf_ihren_knoepfen(neue_installation):
    client = neue_installation()
    beispieldaten(client)

    def seite(adresse: str, sprache: str = "de") -> str:
        client.cookies.set("sprache", sprache)
        return unescape(client.get(adresse, headers=HTML).text)

    # open positions: "Erfassen" creates the rolls, "Verwerfen" is a word
    positionen = seite("/wareneingang/positionen")
    assert '<button type="submit">Erfassen</button>' in positionen
    assert '<button type="submit">Verwerfen</button>' in positionen
    assert 'class="symbol"' not in positionen.split("</header>")[1]  # words, no symbol button
    assert "Übernehmen" not in positionen
    positionen = seite("/wareneingang/positionen", "en")
    assert ">Add</button>" in positionen and ">Discard</button>" in positionen and "Take over" not in positionen
    assert "Eingelesenes erfassen" in seite("/wareneingang")

    # a link of a sort is created like everything else; a changed value is saved
    sorte = seite("/sorten/1")
    assert 'aria-label="Link anlegen">Anlegen</button>' in sorte and "Hinzufügen" not in sorte
    rolle = seite("/rollen/3")
    assert ">Ändern</button>" not in rolle
    assert re.search(r'action="/rollen/3/lieferform".*?<button type="submit">Speichern</button>', rolle, re.S)
