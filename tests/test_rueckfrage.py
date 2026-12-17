"""E-248: every deleting and everything else that cannot be undone asks
first - and nothing else does.

The question is a building block: a form carries `data-rueckfrage="..."`,
a script in `base.html` asks it before the form is sent. So the rule can
be checked on the templates themselves, for every page at once.
"""
from __future__ import annotations

import re
from html import unescape
from pathlib import Path

from seiten import HTML, beispieldaten

VORLAGEN = Path(__file__).resolve().parent.parent / "app" / "templates"
FORMULAR = re.compile(r"<form\b[^>]*>", re.S)
# What has no way back: deleting (also discarding a position and ending
# somebody's session), reporting a roll as used up, replacing the
# password of an account, and restoring a backup over the data (E-309). A new action of that kind gets one of these
# endings or is added here - together with its question.
# "Auspacken" is not in this list: "Wieder verpacken" is its way back (E-249).
OHNE_WEG_ZURUECK = re.compile(r'action="[^"]*/(loeschen|verwerfen|verbraucht|widerrufen|passwort-zuruecksetzen|wiederherstellen)"')
# The delete button of a list row is a building block (O-92): its form with
# the question stands once in _macros.html, each call names the address.
LOESCH_MAKRO = re.compile(r'knopf_loeschen\((.*?)\) \}\}')
MAKRO_ADRESSE_OHNE_WEG_ZURUECK = re.compile(r'^[^,]*"/(loeschen|verwerfen|verbraucht|widerrufen|passwort-zuruecksetzen)"\s*,')


def test_alles_nicht_umkehrbare_fragt_nach_und_sonst_nichts():
    fragt, fehlt, zuviel = 0, [], []
    for vorlage in sorted(VORLAGEN.glob("*.html")):
        text = vorlage.read_text(encoding="utf-8")
        # no question written as a script next to the form any more
        assert "onsubmit=" not in text, vorlage.name
        if vorlage.name == "_macros.html":
            # the definition of knopf_loeschen: checked at each call below
            text = text.replace('<form method="post" action="{{ action }}" data-rueckfrage="{{ frage }}">', "")
        for aufruf in LOESCH_MAKRO.findall(text):
            fragt += 1
            if not MAKRO_ADRESSE_OHNE_WEG_ZURUECK.search(aufruf):
                zuviel.append((vorlage.name, aufruf))
        for formular in FORMULAR.findall(text):
            ohne_weg_zurueck = bool(OHNE_WEG_ZURUECK.search(formular))
            hat_frage = "data-rueckfrage=" in formular
            fragt += hat_frage
            if ohne_weg_zurueck and not hat_frage:
                fehlt.append((vorlage.name, formular))
            if hat_frage and not ohne_weg_zurueck:
                zuviel.append((vorlage.name, formular))
    assert not fehlt, fehlt
    assert not zuviel, zuviel
    assert fragt == 21  # guards the search itself: it must find the forms (+2 inventory check, E-275; +1 colour scheme, E-282; +1 API token, E-286; +1 restore, E-309)


def test_die_frage_nennt_worum_es_geht(neue_installation):
    client = neue_installation()
    beispieldaten(client)

    def seite(adresse: str, sprache: str = "de") -> str:
        client.cookies.set("sprache", sprache)
        return unescape(client.get(adresse, headers=HTML).text)

    # roll 2 is in use: reporting it as used up cannot be taken back
    assert ('data-rueckfrage="Rolle #2 als verbraucht melden? Das lässt sich nicht rückgängig machen."'
            in seite("/rollen/2"))
    assert 'data-rueckfrage="Mark roll #2 as used up? This cannot be undone."' in seite("/rollen/2", "en")
    # a link of a filament: asked with its name
    assert 'data-rueckfrage="„Shop“ wirklich löschen?"' in seite("/sorten/1")
    assert 'data-rueckfrage="Really delete “Shop”?"' in seite("/sorten/1", "en")
