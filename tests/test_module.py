"""Tests for the module scaffold (E-214).

The promise to whoever runs the app: a module is switched in one place,
and then it is there everywhere or gone everywhere. The promise to whoever
builds a module: describe it once, the core does the rest. These tests
hold both - for every module in the list, including ones added later.
"""

from __future__ import annotations

import re

import pytest
from fastapi.routing import APIRoute

from seiten import HTML, SCHALTBARE_MODULE, beispieldaten, module_schalten
from test_kernablaeufe import bestand


def konkret(pfad_muster: str) -> str:
    """A real address for a route pattern: /rollen/{item_id} -> /rollen/1."""
    return re.sub(r"\{[^}]+\}", "1", pfad_muster)


def routen(app) -> list[APIRoute]:
    return [route for route in app.routes if isinstance(route, APIRoute)]


def test_modul_beschreibungen_sind_stimmig(neue_installation):
    client = neue_installation()
    from app.core.module_flags import zustaendige_module
    from app.modules import MODUL_JE_KEY, MODULE

    assert len(MODUL_JE_KEY) == len(MODULE), "zwei Module mit demselben key"
    assert tuple(m.key for m in MODULE if m.einrichtung is None) == SCHALTBARE_MODULE
    adressen = [konkret(route.path) for route in routen(client.app)]

    for modul in MODULE:
        for noetig in modul.braucht:
            assert noetig in MODUL_JE_KEY, f"{modul.key} braucht unbekanntes Modul {noetig}"
        assert modul.pfade, f"{modul.key}: ohne Adressen wäre »aus« wirkungslos"
        # Every pattern must hit a page that exists - a typing error in a
        # pattern would otherwise leave pages unprotected without notice.
        for muster in modul.pfade:
            assert any(re.fullmatch(muster, a) for a in adressen), f"{modul.key}: {muster} trifft keine Seite"
        if modul.einrichtung:
            # The set-up page must stay reachable while the module is off.
            assert modul not in zustaendige_module(modul.einrichtung)
        if modul.seite:
            assert modul.seite in adressen, f"{modul.key}: Seite {modul.seite} gibt es nicht"

    # Pages that live in the package of a module belong to that module.
    for route in routen(client.app):
        teile = route.endpoint.__module__.split(".")
        if teile[:2] != ["app", "modules"]:
            continue
        modul = MODUL_JE_KEY[teile[2]]
        adresse = konkret(route.path)
        if modul.einrichtung and adresse.startswith(modul.einrichtung):
            continue
        assert modul in zustaendige_module(adresse), (
            f"{adresse} liegt im Paket von {modul.key}, steht aber nicht in dessen »pfade«"
        )


@pytest.mark.parametrize("ausgeschaltet", SCHALTBARE_MODULE)
def test_aus_heisst_ueberall_aus(neue_installation, ausgeschaltet):
    client = neue_installation()
    beispieldaten(client)
    module_schalten(client, aus=(ausgeschaltet,))

    from app.core.module_flags import zustaendige_module
    from app.modules import MODUL_JE_KEY, MODULE

    # Off in effect: the module itself and everything that needs it.
    aus = {ausgeschaltet} | {m.key for m in MODULE if ausgeschaltet in m.braucht}
    aus.add("anmeldung")  # off by default in this installation

    def gesperrt(adresse: str) -> bool:
        zustaendig = zustaendige_module(adresse)
        return bool(zustaendig) and all(m.key in aus for m in zustaendig)

    geprueft = 0
    for route in routen(client.app):
        adresse = konkret(route.path)
        if gesperrt(adresse):
            # Whatever is sent to it: the page of the module does not answer.
            for methode in route.methods - {"HEAD"}:
                antwort = client.request(methode, adresse, headers=HTML)
                assert antwort.status_code == 403, f"{methode} {adresse}: {antwort.status_code}"
                assert "ist ausgeschaltet" in antwort.text and "<nav" in antwort.text
                geprueft += 1
        elif "GET" in route.methods and zustaendige_module(adresse):
            # Pages of modules that are on must not be blocked by mistake.
            antwort = client.get(adresse, headers=HTML)
            assert "ist ausgeschaltet" not in antwort.text, f"{adresse} fälschlich gesperrt"
    assert geprueft > 0

    # The same answer for scripts, as JSON.
    eine = next(konkret(r.path) for r in routen(client.app) if gesperrt(konkret(r.path)) and "GET" in r.methods)
    assert "ausgeschaltet" in client.get(eine).json()["detail"]

    # Menu and settings overview show the module only while it is on.
    start = client.get("/?location_id=1", headers=HTML).text
    for modul in MODULE:
        if modul.menue is not None:
            im_menue = f'href="{modul.menue.adresse}"' in start
            assert im_menue == (not gesperrt(modul.menue.adresse)), f"Menüpunkt {modul.menue.adresse}"
    # A module's tile is where its work is done: what is set up under the
    # settings (mail inbox), what is daily work under "Wareneingang"
    # (connectors, E-242) - and nowhere while the module is off.
    for key, ort in (("mail_posteingang", "/einstellungen"), ("konnektoren", "/wareneingang")):
        kachel = f'class="kachel" href="{MODUL_JE_KEY[key].seite}"' in client.get(ort, headers=HTML).text
        assert kachel == (not gesperrt(MODUL_JE_KEY[key].seite)), f"Kachel {key}"
    assert "/einstellungen/konnektoren" not in client.get("/einstellungen", headers=HTML).text

    # The base product does not notice any of it.
    assert bestand(client, 1, 1) == 2
    assert client.get("/rollen/3", headers=HTML).status_code == 200


def test_alles_aus_und_das_basisprodukt_laeuft(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    module_schalten(client, aus=SCHALTBARE_MODULE)
    for adresse in ["/?location_id=1", "/sorten", "/sorten/1", "/rollen/3", "/rollen/neu", "/einstellungen",
                    "/einstellungen/module", "/standorte", "/hersteller", "/materialien", "/hilfe"]:
        assert client.get(adresse, headers=HTML).status_code == 200, adresse
    rolle = client.get("/rollen/3", headers=HTML).text
    assert 'id="tag-schreiben-knopf"' not in rolle and "Etikett drucken" not in rolle
    start = client.get("/?location_id=1", headers=HTML).text
    assert 'href="/katalog"' not in start and 'href="/etiketten"' not in start
    assert bestand(client, 1, 1) == 2


def test_anmeldung_aus_ihre_seiten_sind_gesperrt_die_einrichtung_nicht(neue_installation):
    client = neue_installation()
    assert client.get("/anmelden", headers=HTML).status_code == 403
    assert client.get("/einstellungen/benutzer", headers=HTML).status_code == 403
    assert client.get("/einstellungen/anmeldung", headers=HTML).status_code == 200


def test_modulseite_nennt_internet_und_abhaengigkeit(neue_installation):
    client = neue_installation()
    module_schalten(client, aus=("konnektoren",))
    seite = client.get("/einstellungen/module", headers=HTML).text
    from app.core.sprache import uebersetze
    from app.modules import MODULE

    for modul in MODULE:
        for schluessel in modul.noetige_texte():
            if not schluessel.endswith((".seite", ".menue")):  # shown only while the module is on
                assert uebersetze("de", schluessel) in seite, schluessel
    # Mail inbox is ticked but has no effect without the connectors - said so.
    assert "Wirkt erst, wenn Konnektoren eingeschaltet ist" in seite


def test_alte_schalter_werden_einmalig_uebernommen(neue_installation):
    """An installation from before E-214 keeps what was switched there."""
    neue_installation()
    from app.core.db import SessionLocal
    from app.core.module_flags import modul_status, schalter_uebernehmen
    from app.models import AppSettings, ModulStatus

    with SessionLocal() as session:
        session.query(ModulStatus).delete()  # as if the table had just been created
        alt = session.get(AppSettings, 1)
        alt.nfc_aktiv = False
        alt.mail_posteingang_aktiv = True
        session.commit()
        schalter_uebernehmen(session)
        session.commit()
        status = modul_status(session)
        # Later changes to the old columns no longer matter.
        alt.nfc_aktiv = True
        session.commit()
        schalter_uebernehmen(session)
        assert modul_status(session)["nfc"] is False
    assert status == {
        "nfc": False,
        "etikettendruck": True,
        "katalog": True,
        "konnektoren": True,  # had no switch before: on
        "mail_posteingang": True,
        "inventur": True,  # had no switch before: its default
        "anmeldung": False,
    }


def test_was_ins_internet_geht_ist_anfangs_aus(neue_installation):
    """E-270 (Peter, 2026-12-01): on a new installation step 2 of the first
    steps fetched the catalog from the internet without asking. Every
    module that calls the internet starts switched off - and an
    installation that already has a stored switch keeps it."""
    from app.modules import MODULE

    internet = [modul.key for modul in MODULE if modul.internet]
    assert set(internet) >= {"katalog", "mail_posteingang"}
    assert not [modul.key for modul in MODULE if modul.internet and modul.standard_aktiv]

    client = neue_installation()
    seite = client.get("/einstellungen/module", headers=HTML).text
    assert not re.search(r'name="modul_katalog"[^>]*checked', seite)
    # The pages that would call the catalog do not, and say why not.
    assert client.get("/hersteller/katalog-vorschlaege", headers=HTML).status_code == 403  # module is off
    assert 'data-nachladen="/hersteller/katalog-vorschlaege"' not in client.get("/hersteller", headers=HTML).text


@pytest.mark.parametrize("adresse", ["/hilfe", "/hersteller", "/materialien", "/sorten/neu"])
def test_katalog_wird_angeboten_und_laesst_sich_dort_einschalten(neue_installation, adresse):
    """Where the catalog would help, the page says what it does and where
    it connects to, and one button switches it on - then back to the page."""
    client = neue_installation()
    seite = client.get(adresse, headers=HTML).text
    assert 'class="card card-narrow modul-angebot"' in seite, adresse
    assert "Lädt die Filamentliste SpoolmanDB von donkie.github.io" in seite  # where it goes
    assert re.search(r'action="/einstellungen/module/katalog/einschalten">\s*<input type="hidden" name="zurueck" value="'
                     + re.escape(adresse) + r'">\s*<button type="submit">Katalog einschalten</button>', seite)

    antwort = client.post("/einstellungen/module/katalog/einschalten", data={"zurueck": adresse})
    assert antwort.status_code == 303 and antwort.headers["location"] == adresse
    nachher = client.get(adresse, headers=HTML).text
    assert "modul-angebot" not in nachher  # switched on: the offer is gone
    assert re.search(r'name="modul_katalog"[^>]*checked', client.get("/einstellungen/module", headers=HTML).text)


def test_angebot_ist_fuer_andere_als_admins_gesperrt_und_nimmt_nur_schaltbare_module(neue_installation):
    from seiten import anmeldung_einrichten, nur_lesen_konto

    client = neue_installation()
    # Not a module, or one with a setup page of its own: nothing to switch here.
    assert client.post("/einstellungen/module/gibtsnicht/einschalten").status_code == 404
    assert client.post("/einstellungen/module/anmeldung/einschalten").status_code == 404
    # Only paths of the app itself as the way back.
    antwort = client.post("/einstellungen/module/nfc/einschalten", data={"zurueck": "https://example.com/"})
    assert antwort.headers["location"] == "/einstellungen/module?erfolg=1"

    # With login: an account that is not an admin sees the offer locked, with the reason.
    anmeldung_einrichten(client)
    module_schalten(client, aus=("katalog",))
    leser = client  # from here on signed in as the account that may only read
    nur_lesen_konto(client, leser)
    seite = leser.get("/hersteller", headers=HTML).text
    assert re.search(r'<button type="submit" disabled aria-describedby="angebot-katalog-grund">Katalog einschalten</button>', seite)
    assert '<p class="sperr-grund" id="angebot-katalog-grund">' in seite
    assert leser.post("/einstellungen/module/katalog/einschalten", data={"zurueck": "/hersteller"}).status_code == 403
