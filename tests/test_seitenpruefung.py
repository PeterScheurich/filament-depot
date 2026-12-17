"""Browser check of every page (E-213).

Opens every page of the app in a real browser (Edge) on a throwaway
installation with example data and measures what the requirements ask for
(E-51, WCAG 2.2 AA): text contrast in every combination of app theme and
system setting, names of all controls, heading structure, target sizes,
page width on a phone, script errors, requests to the internet.

Findings are compared with tests/bekannte_abweichungen.json, the list of
deviations that existed when this check was introduced (O-71, O-70). The
test fails when

  - a NEW finding appears (something got worse), or
  - a listed finding has disappeared (something was fixed - then the list
    has to shrink, so it can never be reached again unnoticed).

After fixing something, rewrite the list and look at the diff:

    .venv\\Scripts\\python -m pytest tests/test_seitenpruefung.py --ausgangsstand-schreiben

What this check cannot do: judge whether a page can be operated sensibly
by keyboard, whether texts are understandable, whether colour is the only
carrier of some information. That still needs a person.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlparse

import httpx
import pytest

from seiten import (
    HTML,
    NEUES_KONTO,
    alle_seiten,
    anmelden,
    anmeldung_einrichten,
    nur_lesen_konto,
    beispieldaten,
    module_schalten,
)

playwright_api = pytest.importorskip(
    "playwright.sync_api", reason="Playwright fehlt: pip install -r requirements-dev.txt"
)

HIER = Path(__file__).resolve().parent
BEKANNT = HIER / "bekannte_abweichungen.json"
PRUEFCODE = (HIER / "seitenpruefung.js").read_text(encoding="utf-8")

# App theme (data-theme, None = "automatisch") x system setting. The two
# mixed combinations are the ones that went wrong before E-207.
KOMBINATIONEN = [
    ("automatisch, System hell", None, "light"),
    ("automatisch, System dunkel", None, "dark"),
    ("dunkel gewählt, System hell", "dunkel", "light"),
    ("hell gewählt, System dunkel", "hell", "dark"),
    ("hoher Kontrast hell, System dunkel", "hell-kontrast", "dark"),
    ("hoher Kontrast dunkel, System hell", "dunkel-kontrast", "light"),
]

# Addresses the pages call on their own and that must not be reached in a
# test: the local NFC helper of the PC (its state would change the result)
# and everything that makes the server fetch the catalogue from the internet.
NICHT_AUFRUFEN = re.compile(r"127\.0\.0\.1:51823|/katalog-vorschlaege|/katalog/laden|/api/katalog|/api/material-beschreibung")


KOPFBEREICH = "(Kopfbereich aller Seiten)"
JEDE_SEITE = "(jede Seite)"


class Pruefer:
    def __init__(self, browser, adresse: str):
        self.browser = browser
        self.adresse = adresse
        self.funde: dict[str, str] = {}
        self.orte: dict[str, set[str]] = {}  # finding -> pages it was seen on
        self.geprueft: set[str] = set()

    def melde(self, seite: str, regel: str, signatur: str, detail: str, kopf: bool = False) -> None:
        """Record a finding. What it is filed under decides whether the same
        defect is recognised again:
        - something in the header shared by all pages counts once, under
          KOPFBEREICH - not once per page;
        - the states of one page ("rolle#verpackt", "rolle#verbraucht")
          count as that one page ("rolle"): same template, same elements."""
        ort = KOPFBEREICH if kopf else seite.split("#")[0]
        self.funde.setdefault(f"{ort} | {regel} | {signatur}", detail)
        self.orte.setdefault(f"{regel} | {signatur}", set()).add(seite)

    def kontext(self, cookies: httpx.Cookies | None = None, sprache: str | None = None):
        kontext = self.browser.new_context(viewport={"width": 1280, "height": 900}, locale="de-DE")
        if sprache:
            kontext.add_cookies([{"name": "sprache", "value": sprache, "url": self.adresse}])
        if cookies is not None:
            kontext.add_cookies(
                [{"name": c.name, "value": c.value, "url": self.adresse} for c in cookies.jar]
            )
        return kontext

    def pruefe(self, kontext, seite) -> None:
        page = kontext.new_page()
        self.geprueft.add(seite.name)
        lokal = urlparse(self.adresse).netloc

        def anfrage(route):
            ziel = route.request.url
            if NICHT_AUFRUFEN.search(ziel):
                return route.abort()
            if urlparse(ziel).netloc != lokal:
                # A page of a self-hosted app has no business calling out.
                self.melde(seite.name, "abruf-ins-internet", urlparse(ziel).netloc, ziel)
                return route.abort()
            return route.continue_()

        page.route("**/*", anfrage)
        page.on("pageerror", lambda fehler: self.melde(seite.name, "skriptfehler", str(fehler)[:80], str(fehler)))

        page.goto(self.adresse + seite.url, wait_until="networkidle")
        # Folded sections count as well - their content is part of the page.
        page.evaluate("document.querySelectorAll('details').forEach(function (d) { d.open = true; })")

        for fund in page.evaluate(PRUEFCODE, {"teil": "struktur"}):
            self.melde(seite.name, fund["regel"], fund["signatur"], fund["detail"], fund["kopf"])

        for name, thema, system in KOMBINATIONEN:
            page.emulate_media(color_scheme=system)
            page.evaluate(
                "(thema) => thema ? document.documentElement.setAttribute('data-theme', thema)"
                " : document.documentElement.removeAttribute('data-theme')",
                thema,
            )
            for fund in page.evaluate(PRUEFCODE, {"teil": "kontrast"}):
                self.melde(seite.name, fund["regel"], fund["signatur"], f"{fund['detail']} ({name})", fund["kopf"])

        page.emulate_media(color_scheme="light")
        page.evaluate("document.documentElement.removeAttribute('data-theme')")
        page.set_viewport_size({"width": 375, "height": 812})
        for fund in page.evaluate(PRUEFCODE, {"teil": "mobil"}):
            self.melde(seite.name, fund["regel"], fund["signatur"], fund["detail"], fund["kopf"])
        page.close()


    def zusammengefasst(self) -> dict[str, str]:
        """Findings, with a request to the internet that EVERY page makes
        (it comes from the shared page frame) counted once."""
        ergebnis = {}
        for schluessel, detail in self.funde.items():
            ort, regel, signatur = schluessel.split(" | ", 2)
            if regel == "abruf-ins-internet" and self.orte[f"{regel} | {signatur}"] >= self.geprueft:
                ort = JEDE_SEITE
            ergebnis.setdefault(f"{ort} | {regel} | {signatur}", detail)
        return ergebnis


def _hilfe_kapitel(client: httpx.Client) -> list[str]:
    return sorted(set(re.findall(r'href="/hilfe/([a-z0-9-]+)"', client.get("/hilfe", headers=HTML).text)))


# The browser itself comes from conftest.py (fixture `browser`), shared
# with the tests that operate the app (test_bedienung.py).


# A page with one planted mistake per rule. If the check ever stops finding
# them, a green result would mean nothing - so the check itself is tested.
FEHLERSEITE = """<!doctype html><html style="--content-max-width: 500px"><head><title>t</title></head>
<body style="background:#ffffff; color:#1a1a1a">
<header><nav><a href="/oben" aria-current="true">Oben</a></nav></header>
<main>
  <h1>Titel</h1><h3>Ebene übersprungen</h3>
  <p style="color:#aaaaaa">Zu heller Text</p>
  <div style="background:#121212"><a href="/x" style="color:#0000ee">Link auf dunklem Grund,</a> wie vor E-207</div>
  <input name="ohne_beschriftung" placeholder="nur Platzhalter">
  <label for="gibt_es_nicht">Beschriftung ins Leere</label>
  <button type="button" aria-label="winzig" style="width:12px;height:12px;padding:0;border:0"></button>
  <p id="doppelt">a</p><p id="doppelt">b</p>
  <input type="number" aria-label="eins"><input type="number" aria-label="zwei" style="background:#cccccc">
  <button type="button">Echter Knopf</button><a class="button" href="/y" style="font-family:serif">Link als Knopf</a>
  <table><thead><tr><th>Menge</th></tr></thead><tbody><tr><td>12</td></tr></tbody></table>
</main></body></html>"""


def test_pruefung_findet_eingebaute_fehler(browser):
    page = browser.new_page()
    page.set_content(FEHLERSEITE)
    struktur = {f["regel"] for f in page.evaluate(PRUEFCODE, {"teil": "struktur"})}
    assert struktur >= {
        "sprache", "ueberschriften", "ohne-namen", "beschriftung-ohne-feld",
        "flaeche-unter-24", "doppelte-id", "internes-kuerzel", "felder-uneinheitlich",
        "knoepfe-uneinheitlich", "inhaltsbreite", "zurueck-fehlt", "zahl-nicht-rechts",
    }, struktur
    kontrast = [f for f in page.evaluate(PRUEFCODE, {"teil": "kontrast"})]
    texte = " ".join(f["detail"] for f in kontrast)
    assert "Zu heller Text" in texte and "Link auf dunklem Grund" in texte, texte
    assert "Titel" not in texte  # good contrast is not reported
    page.set_viewport_size({"width": 375, "height": 812})
    assert "flaeche-unter-44" in {f["regel"] for f in page.evaluate(PRUEFCODE, {"teil": "mobil"})}
    page.close()


def test_seitenpruefung(laufende_app, browser, request):
    pruefer = Pruefer(browser, laufende_app)
    with httpx.Client(base_url=laufende_app) as client:
        beispieldaten(client)
        seiten = alle_seiten(_hilfe_kapitel(client))

        # 1. Login switched off - the default state of an installation.
        kontext = pruefer.kontext()
        for seite in (s for s in seiten if s.phase == "offen"):
            pruefer.pruefe(kontext, seite)
        kontext.close()

        # The same installation in English, for the pages already converted.
        kontext = pruefer.kontext(sprache="en")
        for seite in (s for s in seiten if s.phase == "englisch"):
            pruefer.pruefe(kontext, seite)
        kontext.close()

        # 2. Login switched on: pages that only exist then, seen by an
        #    admin, by nobody, and by an account that must set a password.
        anmeldung_einrichten(client)
        client.post("/einstellungen/anmeldung/qr-tag", data={"erlaubt": "on"})
        with httpx.Client(base_url=laufende_app) as neues_konto, httpx.Client(base_url=laufende_app) as leser:
            anmelden(neues_konto, NEUES_KONTO)
            nur_lesen_konto(client, leser)
            sichten = {"admin": client.cookies, "neu": neues_konto.cookies, "anonym": None, "leser": leser.cookies}
            for phase, cookies in sichten.items():
                kontext = pruefer.kontext(cookies)
                for seite in (s for s in seiten if s.phase == phase):
                    pruefer.pruefe(kontext, seite)
                kontext.close()

            # 3. One module switched off: what its addresses answer then.
            module_schalten(client, aus=("katalog",))
            kontext = pruefer.kontext(client.cookies)
            for seite in (s for s in seiten if s.phase == "katalog-aus"):
                pruefer.pruefe(kontext, seite)
            kontext.close()

            # 4. An inventory check running at location 1 (E-275).
            client.post("/inventur/starten", data={"location_id": "1"})
            kontext = pruefer.kontext(client.cookies)
            for seite in (s for s in seiten if s.phase == "inventur"):
                pruefer.pruefe(kontext, seite)
            kontext.close()

    gefunden = pruefer.zusammengefasst()
    if request.config.getoption("--ausgangsstand-schreiben"):
        BEKANNT.write_text(
            json.dumps(dict(sorted(gefunden.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
        pytest.skip(f"Ausgangsstand neu geschrieben: {len(gefunden)} bekannte Abweichungen. Diff ansehen!")

    bekannt = json.loads(BEKANNT.read_text(encoding="utf-8")) if BEKANNT.exists() else {}
    neu = sorted(set(gefunden) - set(bekannt))
    erledigt = sorted(set(bekannt) - set(gefunden))

    meldung = []
    if neu:
        meldung.append(f"{len(neu)} NEUE Abweichung(en) – beheben, nicht in die Liste aufnehmen:")
        meldung += [f"  {schluessel}\n      {gefunden[schluessel]}" for schluessel in neu]
    if erledigt:
        meldung.append(
            f"{len(erledigt)} bekannte Abweichung(en) gibt es nicht mehr – Liste mit "
            "--ausgangsstand-schreiben neu schreiben:"
        )
        meldung += [f"  {schluessel}" for schluessel in erledigt]
    assert not meldung, "\n" + "\n".join(meldung) + f"\n(weiterhin bekannt: {len(set(bekannt) & set(gefunden))})"
