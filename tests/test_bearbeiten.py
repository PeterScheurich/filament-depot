"""E-250: the pencil is the way to edit, everywhere - a name as a link
only leads to looking at something. And what can be created can be edited.

The first two tests check the rule on the templates themselves, for every
page at once; the others the three small forms that came with it
(location, manufacturer, storage).
"""
from __future__ import annotations

import re
from html import unescape
from pathlib import Path

from seiten import HTML, beispieldaten

VORLAGEN = Path(__file__).resolve().parent.parent / "app" / "templates"
VERWEIS = re.compile(r"<a\b[^>]*>.*?</a>", re.S)
# Addresses that open a form for something that exists: ".../bearbeiten",
# the inline form of a link ("?link_bearbeiten=") and the mailbox, whose
# form has an address of its own without that ending.
ZUM_FORMULAR = re.compile(r'href="[^"]*(bearbeiten|/postfaecher/\{\{[^"]*\}\}")')

# Links to a form that are not the pencil: references from another page
# to a mailbox or a rule. Neither has a page for looking at it, so the
# reference ends in its form - an exception Peter agreed to (E-251).
# Nothing else joins this list without asking him.
VERWEISE_AUF_EIN_FORMULAR = {
    ("mail_abrufen.html", "ziel_waehlen"),  # "choose a target" of a rule without one
    ("mail_regeln.html", "regel.mailbox.bezeichnung"),  # the mailbox of a rule
    ("postfach_form.html", "regel.bezeichnung"),  # the rules of a mailbox
}

# Lists with a bin in the row, but without a pencil - and why.
OHNE_STIFT = {
    "rolle.html": "the page of the roll itself; its fields are changed on it",
    "sorten.html": "the name leads to the page of the sort, the pencil is there",
}


def test_der_weg_zum_bearbeiten_ist_ueberall_der_stift():
    stifte, andere = 0, set()
    for vorlage in sorted(VORLAGEN.glob("*.html")):
        text = vorlage.read_text(encoding="utf-8")
        # The pencil of a list row is a building block (O-92): its look is
        # defined once in _macros.html (checked in test_woerter and
        # test_bausteine); each call leads to a form.
        for ziel in re.findall(r"\{\{ knopf_bearbeiten\((.*?), t\(", text):
            assert "bearbeiten" in ziel or "/postfaecher/" in ziel, (vorlage.name, ziel)
            stifte += 1
        for verweis in VERWEIS.findall(text):
            anfang = verweis[: verweis.index(">") + 1]
            if not ZUM_FORMULAR.search(anfang):
                continue
            if '{{ symbol("bearbeiten") }}' in verweis:
                # one look everywhere: symbol button, named, with the same tooltip
                assert "icon-button" in anfang, (vorlage.name, anfang)
                assert 'title="{{ t("allgemein.bearbeiten") }}"' in anfang, (vorlage.name, anfang)
                assert "aria-label=" in anfang, (vorlage.name, anfang)
                stifte += 1
            else:
                bekannt = [kennung for datei, kennung in VERWEISE_AUF_EIN_FORMULAR
                           if datei == vorlage.name and kennung in verweis]
                assert bekannt, f"{vorlage.name}: a name or text as the way to a form: {verweis}"
                andere.add((vorlage.name, bekannt[0]))
    assert andere == VERWEISE_AUF_EIN_FORMULAR  # an entry that is gone is taken out here
    assert stifte == 13  # guards the search itself: it must find the pencils (+1 API token, E-286)


def test_was_sich_loeschen_laesst_laesst_sich_auch_bearbeiten():
    ohne = []
    for vorlage in sorted(VORLAGEN.glob("*.html")):
        text = vorlage.read_text(encoding="utf-8")
        stift = '{{ symbol("bearbeiten") }}' in text or "{{ knopf_bearbeiten(" in text
        if '/loeschen"' in text and not stift:
            ohne.append(vorlage.name)
    assert ohne == sorted(OHNE_STIFT), ohne


def test_stift_in_jeder_zeile_und_der_name_ist_kein_weg_zum_formular(neue_installation):
    client = neue_installation()
    beispieldaten(client)

    def seite(adresse: str, sprache: str = "de") -> str:
        client.cookies.set("sprache", sprache)
        return unescape(client.get(adresse, headers=HTML).text)

    for adresse, ziel, name_de, name_en in [
        ("/standorte", "/standorte/1/bearbeiten", "Standort „Werkstatt“ bearbeiten", "Edit location “Werkstatt”"),
        ("/hersteller", "/hersteller/1/bearbeiten",
         "Hersteller „Testhersteller“ bearbeiten", "Edit manufacturer “Testhersteller”"),
        ("/lager", "/lager/2/bearbeiten", "Lager „Kiste 2“ bearbeiten", "Edit storage “Kiste 2”"),
        ("/einstellungen/posteingang", "/einstellungen/posteingang/postfaecher/1",
         "Postfach „Testpostfach“ bearbeiten", "Edit mailbox “Testpostfach”"),
    ]:
        for sprache, name in (("de", name_de), ("en", name_en)):
            text = seite(adresse, sprache)
            assert re.search(rf'<a href="{re.escape(ziel)}" class="button icon-button"[^>]*'
                             rf'aria-label="{re.escape(name)}"><svg class="symbol"[^>]*>.*?</svg></a>', text), (adresse, sprache)
    # the name of the mailbox is text now, not a second way to its form
    assert ">Testpostfach</a>" not in seite("/einstellungen/posteingang")


def test_standort_hersteller_und_lager_lassen_sich_umbenennen(neue_installation):
    client = neue_installation()
    beispieldaten(client)

    def seite(adresse: str) -> str:
        return unescape(client.get(adresse, headers=HTML).text)

    def umbenennen(adresse: str, name: str) -> str:
        antwort = client.post(adresse, data={"name": name})
        assert antwort.status_code == 303
        return antwort.headers["location"]

    # the form: a way back, the present name, a button to save
    formular = seite("/standorte/1/bearbeiten")
    assert "<h1>Standort bearbeiten</h1>" in formular and 'href="/standorte">← Standorte</a>' in formular
    assert 'name="name" required value="Werkstatt"' in formular and ">Speichern</button>" in formular

    # location: surrounding blanks are dropped, the rolls stay where they are
    assert umbenennen("/standorte/1/bearbeiten", "  Werkstatt Süd ") == "/standorte"
    assert "Werkstatt Süd" in seite("/standorte")
    assert "Werkstatt Süd" in seite("/rollen/3")
    # a name that is taken or empty: a message on the form, nothing changed
    assert umbenennen("/standorte/1/bearbeiten", "Keller").startswith("/standorte/1/bearbeiten?fehler=")
    assert umbenennen("/standorte/1/bearbeiten", "   ").startswith("/standorte/1/bearbeiten?fehler=")
    assert umbenennen("/standorte/1/bearbeiten", "Werkstatt Süd") == "/standorte"  # its own name is no clash
    assert "Der Name darf nicht leer sein." in seite(
        "/standorte/1/bearbeiten?fehler=Der%20Name%20darf%20nicht%20leer%20sein.")
    assert 'value="Werkstatt Süd"' in seite("/standorte/1/bearbeiten")

    # manufacturer: its sorts follow
    assert umbenennen("/hersteller/1/bearbeiten", "Neuhersteller") == "/hersteller"
    assert "Neuhersteller" in seite("/sorten/1") and "Testhersteller" not in seite("/sorten")
    client.post("/hersteller", data={"name": "Zweiter"})
    assert umbenennen("/hersteller/2/bearbeiten", "Neuhersteller").startswith("/hersteller/2/bearbeiten?fehler=")
    # the catalogue and the connectors find it by its name - said on the form
    assert "erkennen einen Hersteller an seinem Namen" in seite("/hersteller/1/bearbeiten")

    # storage: unique within its location only
    assert "Lager am Standort „Werkstatt Süd“." in seite("/lager/1/bearbeiten")
    assert umbenennen("/lager/1/bearbeiten", "Kiste 2").startswith("/lager/1/bearbeiten?fehler=")
    assert umbenennen("/lager/1/bearbeiten", "").startswith("/lager/1/bearbeiten?fehler=")
    assert umbenennen("/lager/1/bearbeiten", "Regal A") == "/lager"
    assert "Regal A" in seite("/lager") and "Regal A" in seite("/rollen/3")
    client.post("/lager/2/funktion", data={"aktiv": "on"})
    client.post("/lager", data={"location_id": "2", "name": "Fach"})  # 3, at the other location
    assert umbenennen("/lager/3/bearbeiten", "Regal A") == "/lager"
    lager = seite("/lager")
    assert lager.count(">Regal A</span>") == 2
    assert "(Standard)" in lager  # renaming does not touch the default

    # what does not exist: the usual error page, in both directions
    for adresse in ("/standorte/99/bearbeiten", "/hersteller/99/bearbeiten", "/lager/99/bearbeiten"):
        assert client.get(adresse, headers=HTML).status_code == 404
        assert client.post(adresse, data={"name": "x"}).status_code == 404
    assert client.get("/lager/99/bearbeiten").json() == {"detail": "Lager nicht gefunden"}

    client.cookies.set("sprache", "en")
    assert "<h1>Edit manufacturer</h1>" in seite("/hersteller/1/bearbeiten")
    assert "Storage at location “Werkstatt Süd”." in seite("/lager/1/bearbeiten")
    assert client.get("/standorte/99/bearbeiten").json() == {"detail": "Location not found"}


def test_hinweis_zum_herstellernamen_nur_mit_katalog_oder_wareneingang(neue_installation):
    from seiten import module_schalten

    client = neue_installation()
    beispieldaten(client)
    module_schalten(client, aus=("katalog", "konnektoren"))
    assert "an seinem Namen" not in client.get("/hersteller/1/bearbeiten", headers=HTML).text
    module_schalten(client, aus=("katalog",))
    assert "an seinem Namen" in client.get("/hersteller/1/bearbeiten", headers=HTML).text


def test_papierkorb_ist_gesperrt_wo_der_server_ablehnen_wuerde(neue_installation):
    """E-264: an entry that is still in use cannot be deleted. Its bin is
    locked and a sentence above the list says why - instead of asking
    "really delete?" and refusing afterwards. The list and the server
    must agree: locked in the list <=> refused by the server."""
    client = neue_installation()
    beispieldaten(client)
    # one entry of each kind that nothing uses
    client.post("/standorte", data={"name": "Leerstand"})
    client.post("/hersteller", data={"name": "Ohne Sorten"})
    client.post("/materialien", data={"name": "Unbenutzt"})

    gesperrt_gesehen = frei_gesehen = 0
    for liste in ("/standorte", "/lager", "/materialien", "/spulentypen", "/hersteller", "/sorten"):
        seite = unescape(client.get(liste, headers=HTML).text)
        knoepfe = re.findall(
            r'<form method="post" action="(/[a-z]+/\d+/loeschen)"[^>]*>\s*<button type="submit" class="icon-button"([^>]*)>',
            seite,
        )
        assert knoepfe, liste
        gesperrt = [adresse for adresse, rest in knoepfe if 'disabled aria-describedby="sperr-grund-verwendet"' in rest]
        frei = [adresse for adresse, rest in knoepfe if "disabled" not in rest]
        assert len(gesperrt) + len(frei) == len(knoepfe), liste
        # the reason stands there exactly when something is locked
        assert ('<p class="sperr-grund" id="sperr-grund-verwendet">' in seite) == bool(gesperrt), liste
        for adresse in gesperrt:
            antwort = client.post(adresse)
            assert "fehler=" in antwort.headers["location"], adresse  # refused, with a message
        for adresse in frei:
            antwort = client.post(adresse)
            assert antwort.status_code == 303 and "fehler=" not in antwort.headers["location"], adresse
        gesperrt_gesehen += len(gesperrt)
        frei_gesehen += len(frei)
    assert gesperrt_gesehen >= 6 and frei_gesehen >= 3, (gesperrt_gesehen, frei_gesehen)

    englisch = client.get("/sorten", headers={**HTML, "cookie": "sprache=en"}).text
    assert "A filament with rolls cannot be deleted" in englisch


def test_jedes_formular_einer_eigenen_seite_endet_mit_der_speichern_leiste(neue_installation):
    """E-263: one building block for the end of a form, so the button of a
    long form is in view and every form says "not saved yet"."""
    client = neue_installation()
    beispieldaten(client)
    for adresse in ["/sorten/neu", "/sorten/1/bearbeiten", "/rollen/neu", "/materialien/1/bearbeiten",
                    "/spulentypen/1/bearbeiten", "/standorte/1/bearbeiten", "/hersteller/1/bearbeiten",
                    "/lager/1/bearbeiten", "/einstellungen/posteingang/postfaecher/1",
                    "/einstellungen/posteingang/regeln/1/bearbeiten", "/einstellungen/vorbelegung",
                    "/einstellungen/farbschemata/neu", "/einstellungen/farbschemata/1/bearbeiten"]:
        seite = client.get(adresse, headers=HTML).text
        assert re.search(
            r'<div class="speichern-leiste">\s*<button type="submit">[^<]+</button>\s*'
            r'<p class="hint" role="status" aria-live="polite"></p>\s*</div>\s*</form>',
            seite,
        ), adresse
        assert 'class="zurueck-link"' in seite, adresse  # and a way back (E-262)
