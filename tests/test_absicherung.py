"""Safeguards from the code review (O-74): things that must not be possible
even with unfriendly input, or that would only show up once the app is
reachable from outside."""

from __future__ import annotations

import sys
from urllib.parse import unquote

from fastapi.testclient import TestClient

from seiten import ADMIN, HTML, NEUES_KONTO, anmelden, anmeldung_einrichten, beispieldaten, module_schalten

# A name as it could come from a catalogue entry or an order mail.
BOESER_NAME = "</script><script>alert(1)</script>"
NEUES_KENNWORT = "selbst-gewaehlt-1"
HTTPS = {"x-forwarded-proto": "https"}  # as set by the reverse proxy


def zweiter_browser(client) -> TestClient:
    """Another client for the same installation, with its own cookies."""
    return TestClient(client.app, follow_redirects=False)


def muss_sich_anmelden(antwort) -> bool:
    return antwort.status_code == 303 and antwort.headers["location"].startswith("/anmelden")


def test_name_kann_den_skriptblock_nicht_beenden(neue_installation):
    """Names are written into the scripts of some pages as data. A name
    containing "</script>" must arrive there as text, not as HTML."""
    client = neue_installation()
    client.post("/standorte", data={"name": BOESER_NAME})
    client.post("/lager/1/funktion", data={"aktiv": "on"})
    client.post("/lager", data={"location_id": "1", "name": BOESER_NAME})
    client.post("/hersteller", data={"name": BOESER_NAME})
    client.post("/materialien", data={"name": BOESER_NAME})
    antwort = client.post(
        "/sorten/neu",
        data={"manufacturer_id": "1", "name": BOESER_NAME, "color_name": BOESER_NAME, "material_id": "1"},
    )
    assert antwort.status_code == 303 and "fehler=" not in antwort.headers["location"]

    for adresse in ("/einstellungen", "/rollen/neu", "/rollen/neu?product_id=1", "/sorten/1/bearbeiten", "/sorten/neu"):
        seite = client.get(adresse, headers=HTML)
        assert seite.status_code == 200, adresse
        assert BOESER_NAME not in seite.text, f"{adresse}: Name steht unverändert in der Seite"
        assert "<script>alert(1)" not in seite.text, adresse
    # The name is still there - as data of the script, in escaped form.
    assert "\\u003c/script\\u003e" in client.get("/rollen/neu", headers=HTML).text


def test_neues_kennwort_beendet_die_anderen_sitzungen(neue_installation):
    admin = neue_installation()
    anmeldung_einrichten(admin)
    geraet_a, geraet_b = zweiter_browser(admin), zweiter_browser(admin)
    anmelden(geraet_a, NEUES_KONTO)
    geraet_a.post("/passwort-setzen", data={"neues_passwort": NEUES_KENNWORT, "passwort_wiederholen": NEUES_KENNWORT})
    anmelden(geraet_b, (NEUES_KONTO[0], NEUES_KENNWORT))
    assert geraet_a.get("/", headers=HTML).status_code == 200
    assert geraet_b.get("/", headers=HTML).status_code == 200

    # Reset by the admin: both devices of the account are signed out, the
    # admin stays signed in.
    admin.post("/einstellungen/benutzer/2/passwort-zuruecksetzen", data={"neues_passwort": "vom-admin-1"})
    assert muss_sich_anmelden(geraet_a.get("/", headers=HTML))
    assert muss_sich_anmelden(geraet_b.get("/", headers=HTML))
    assert admin.get("/", headers=HTML).status_code == 200

    # The account sets its own password on device A: A stays signed in,
    # device B (still on the password from the admin) is signed out.
    anmelden(geraet_a, (NEUES_KONTO[0], "vom-admin-1"))
    anmelden(geraet_b, (NEUES_KONTO[0], "vom-admin-1"))
    geraet_a.post("/passwort-setzen", data={"neues_passwort": NEUES_KENNWORT, "passwort_wiederholen": NEUES_KENNWORT})
    assert geraet_a.get("/", headers=HTML).status_code == 200
    assert muss_sich_anmelden(geraet_b.get("/", headers=HTML))

    # An admin resetting the own password is not thrown out by it.
    admin.post("/einstellungen/benutzer/1/passwort-zuruecksetzen", data={"neues_passwort": "admin-neu-1"})
    assert admin.get("/", headers=HTML).headers.get("location") == "/passwort-setzen"


def test_sitzungs_cookie_bei_https_nur_ueber_https(neue_installation):
    client = neue_installation()
    anmeldung_einrichten(client)
    zugang = {"username": ADMIN[0], "password": ADMIN[1]}

    ueber_https = zweiter_browser(client).post("/anmelden", data=zugang, headers=HTTPS)
    assert "secure" in ueber_https.headers["set-cookie"].lower()
    assert "httponly" in ueber_https.headers["set-cookie"].lower()

    # Without https the cookie must still work, or nobody could sign in.
    ohne_https = zweiter_browser(client).post("/anmelden", data=zugang)
    assert "secure" not in ohne_https.headers["set-cookie"].lower()


def test_healthz_antwortet_auch_bei_eingeschalteter_anmeldung(neue_installation):
    client = neue_installation()
    anmeldung_einrichten(client)
    antwort = zweiter_browser(client).get("/healthz")
    assert antwort.status_code == 200 and antwort.json() == {"status": "ok"}


def test_zu_grosse_datei_gibt_eine_meldung(neue_installation, monkeypatch):
    client = neue_installation()
    module_schalten(client)
    # Limit 0 MB: every file with content is too large - without having to
    # build a file of many megabytes.
    monkeypatch.setattr(sys.modules["app.main"], "IMPORT_HOECHSTENS_MB", 0)
    monkeypatch.setattr(sys.modules["app.modules.konnektoren.router"], "MAIL_HOECHSTENS_MB", 0)

    sicherung = client.post("/einstellungen/import", files={"datei": ("sicherung.json", b"{}")})
    assert sicherung.status_code == 303
    assert "zu groß – höchstens 0 MB" in unquote(sicherung.headers["location"])

    mail = client.post(
        "/wareneingang/bambu-bestellmail/hochladen", files={"datei": ("bestellung.eml", b"x")}
    )
    assert mail.status_code == 303
    assert "zu groß – höchstens 0 MB" in unquote(mail.headers["location"])


def test_qr_adresse_im_export_wie_im_browser(neue_installation):
    """Behind the reverse proxy the app itself is reached by http. The
    address in the exported QR code must be the one the browser uses."""
    client = neue_installation()
    beispieldaten(client)
    client.post("/rollen/3/etikett-drucken")
    ueber_https = client.get("/etiketten/export.csv", params={"item_ids": "3"}, headers=HTTPS)
    assert ueber_https.status_code == 200
    assert "https://testserver/rollen/3" in ueber_https.text
    ohne = client.get("/etiketten/export.csv", params={"item_ids": "3"})
    assert "http://testserver/rollen/3" in ohne.text


# --- Forms sent by a foreign web page (E-234) ---------------------------

FREMD = "https://boese.example"


def standorte(client) -> str:
    return client.get("/standorte", headers=HTML).text


def test_fremde_seite_kann_nichts_aendern(neue_installation):
    """Without any login: a foreign page makes the browser send a form."""
    client = neue_installation()

    # Plain http in the home network: the browser names the sending page.
    antwort = client.post("/standorte", data={"name": "Fremd-A"}, headers={"origin": FREMD, **HTML})
    assert antwort.status_code == 403
    assert "nicht von einer Seite dieser App" in antwort.text
    assert "Es wurde nichts geändert." in antwort.text
    # https or localhost: the browser gives its own verdict.
    for urteil in ("cross-site", "same-site"):
        antwort = client.post("/standorte", data={"name": "Fremd-B"}, headers={"sec-fetch-site": urteil})
        assert antwort.status_code == 403, urteil
        # A script (no "text/html") gets the reason as JSON, not a page.
        assert "nicht von einer Seite dieser App" in antwort.json()["detail"]
    # Hidden origin (local file, sandboxed frame).
    assert client.post("/standorte", data={"name": "Fremd-C"}, headers={"origin": "null"}).status_code == 403
    # Deleting and the login form are covered like everything else.
    client.post("/standorte", data={"name": "Bleibt"})
    assert client.post("/standorte/1/loeschen", headers={"origin": FREMD}).status_code == 403
    assert client.post("/anmelden", data={"username": "a", "password": "b"}, headers={"origin": FREMD}).status_code == 403

    seite = standorte(client)
    assert "Bleibt" in seite
    assert "Fremd-" not in seite

    # Reading is never refused: a link from elsewhere (QR code, mail) works.
    assert client.get("/standorte", headers={"origin": FREMD, "sec-fetch-site": "cross-site", **HTML}).status_code == 200


def test_eigene_seite_darf_aendern(neue_installation):
    client = neue_installation()
    wege = {
        # the browser's verdict
        "Urteil": {"sec-fetch-site": "same-origin"},
        # plain http: address of the sending page = address called
        "Adresse": {"origin": "http://testserver"},
        # behind a reverse proxy that passes the name on
        "Proxy": {"origin": "https://filament.example", "host": "intern:8000", "x-forwarded-host": "filament.example"},
        # behind a proxy that passes nothing on, current browser over https:
        # the verdict counts, the addresses are not compared at all
        "Proxy-ohne-Namen": {"origin": "https://filament.example", "host": "intern:8000", "sec-fetch-site": "same-origin"},
        # no browser at all (script, later Home Assistant)
        "Programm": {},
    }
    for name, kopf in wege.items():
        antwort = client.post("/standorte", data={"name": name}, headers=kopf)
        assert antwort.status_code == 303 and "fehler=" not in antwort.headers["location"], name
    seite = standorte(client)
    for name in wege:
        assert name in seite

    # Older browser behind a proxy that passes nothing on: refused - this
    # is the case the README describes.
    antwort = client.post(
        "/standorte", data={"name": "Alt"}, headers={"origin": "https://filament.example", "host": "intern:8000"}
    )
    assert antwort.status_code == 403


def test_meldung_auf_englisch(neue_installation):
    client = neue_installation()
    client.cookies.set("sprache", "en")
    antwort = client.post("/standorte", data={"name": "x"}, headers={"origin": FREMD, **HTML})
    assert antwort.status_code == 403
    assert "Not carried out" in antwort.text
    assert "did not come from a page of this app" in antwort.text


# --- Sessions end after 90 days without use (E-235) ----------------------


def sitzung_zuletzt_genutzt_vor(tagen: int, user_id: int) -> None:
    """Pretend the sessions of an account were last used that long ago."""
    from datetime import datetime, timedelta

    from sqlalchemy import select

    from app.core.db import SessionLocal
    from app.models.user import UserSession

    with SessionLocal() as session:
        for zeile in session.execute(select(UserSession).where(UserSession.user_id == user_id)).scalars():
            zeile.last_used_at = datetime.utcnow() - timedelta(days=tagen)
        session.commit()


def test_sitzung_endet_nach_90_tagen_ohne_nutzung(neue_installation):
    admin = neue_installation()
    anmeldung_einrichten(admin)
    geraet = zweiter_browser(admin)
    anmelden(geraet, NEUES_KONTO)
    geraet.post("/passwort-setzen", data={"neues_passwort": NEUES_KENNWORT, "passwort_wiederholen": NEUES_KENNWORT})

    # 89 days: still signed in - and using it counts as use again.
    sitzung_zuletzt_genutzt_vor(89, user_id=2)
    assert geraet.get("/", headers=HTML).status_code == 200
    liste = admin.get("/einstellungen/sitzungen", headers=HTML).text
    assert "Abgelaufen" not in liste
    assert "endet von selbst, wenn sie 90 Tage nicht genutzt wurde" in liste

    # 91 days: over. The list says why, and offers nothing to sign out.
    sitzung_zuletzt_genutzt_vor(91, user_id=2)
    assert muss_sich_anmelden(geraet.get("/", headers=HTML))
    liste = admin.get("/einstellungen/sitzungen", headers=HTML).text
    assert "Abgelaufen – 90 Tage nicht genutzt" in liste
    zeile = [z for z in liste.split("<tr>") if "Abgelaufen" in z][0]
    assert "/widerrufen" not in zeile
    # The attempt itself must not have revived the session.
    assert muss_sich_anmelden(geraet.get("/", headers=HTML))

    # Signing in again works as usual.
    anmelden(geraet, (NEUES_KONTO[0], NEUES_KENNWORT))
    assert geraet.get("/", headers=HTML).status_code == 200

    admin.cookies.set("sprache", "en")
    assert "Expired – not used for 90 days" in admin.get("/einstellungen/sitzungen", headers=HTML).text


# --- "Nur lesen" really only reads (E-117, E-237) -------------------------

LESEN = ("lesen", "vorlaeufig-2")


def nur_lesen_konto(admin) -> TestClient:
    """A signed-in browser of an account with the role "Nur lesen"."""
    antwort = admin.post(
        "/einstellungen/benutzer", data={"username": LESEN[0], "password": LESEN[1], "rolle": "nur_lesen"}
    )
    assert antwort.status_code == 303 and "fehler=" not in antwort.headers["location"]
    browser = zweiter_browser(admin)
    anmelden(browser, LESEN)
    browser.post("/passwort-setzen", data={"neues_passwort": NEUES_KENNWORT, "passwort_wiederholen": NEUES_KENNWORT})
    return browser


def test_nur_lesen_darf_ansehen_aber_nichts_aendern(neue_installation):
    admin = neue_installation()
    beispieldaten(admin)
    anmeldung_einrichten(admin)
    lesen = nur_lesen_konto(admin)

    # Looking at things works, including the export.
    for adresse in ("/", "/sorten", "/sorten/1", "/rollen/3", "/standorte", "/etiketten", "/hilfe"):
        assert lesen.get(adresse, headers=HTML).status_code == 200, adresse
    assert lesen.get("/etiketten/export.csv", params={"item_ids": "3"}).status_code == 200

    # Changing does not - as a page of the app with the reason ...
    antwort = lesen.post("/standorte", data={"name": "Von-Lesen"}, headers=HTML)
    assert antwort.status_code == 403
    assert "Nicht erlaubt" in antwort.text
    assert "darf nur lesen" in antwort.text
    assert "Von-Lesen" not in admin.get("/standorte", headers=HTML).text
    # ... and for the scripts of a page (write tag) as JSON.
    antwort = lesen.post("/rollen/4/tag-schreiben", data={"vorhandene_id": "fremdtag"})
    assert antwort.status_code == 403 and "darf nur lesen" in antwort.json()["detail"]
    assert lesen.post("/rollen/4/verbraucht").status_code == 403
    assert "verbraucht" not in admin.get("/rollen/4", headers=HTML).text.split("<h1")[1][:400].lower()

    # The other two roles are not affected.
    standard = zweiter_browser(admin)
    anmelden(standard, NEUES_KONTO)
    standard.post("/passwort-setzen", data={"neues_passwort": NEUES_KENNWORT, "passwort_wiederholen": NEUES_KENNWORT})
    assert standard.post("/standorte", data={"name": "Von-Standard"}).status_code == 303
    assert admin.post("/standorte", data={"name": "Von-Admin"}).status_code == 303

    # Signing out is the one thing a read-only account sends itself.
    assert lesen.post("/abmelden").status_code == 303
    assert muss_sich_anmelden(lesen.get("/", headers=HTML))


def test_datensicherung_nur_fuer_admin_konten(neue_installation):
    """The backup holds accounts (password hashes), API tokens and all
    settings: with login active only an admin exports or imports it
    (O-93, Peter 2026-12-14). Other accounts see the page with the
    controls locked and the reason above them (E-259)."""
    import io

    admin = neue_installation()
    beispieldaten(admin)
    anmeldung_einrichten(admin)
    standard = zweiter_browser(admin)
    anmelden(standard, NEUES_KONTO)
    standard.post("/passwort-setzen", data={"neues_passwort": NEUES_KENNWORT, "passwort_wiederholen": NEUES_KENNWORT})
    lesen = nur_lesen_konto(admin)

    for konto in (standard, lesen):
        seite = konto.get("/einstellungen/datensicherung", headers=HTML)
        assert seite.status_code == 200
        assert 'id="sperr-grund-admin"' in seite.text and "Admin-Konten vorbehalten" in seite.text
        assert 'href="/einstellungen/export"' not in seite.text
        assert konto.get("/einstellungen/export").status_code == 403
        datei = {"datei": ("s.json", io.BytesIO(b"{}"), "application/json")}
        assert konto.post("/einstellungen/import", files=datei).status_code == 403
        datei = {"datei": ("s.json", io.BytesIO(b"{}"), "application/json")}
        assert konto.post("/einstellungen/wiederherstellen", files=datei).status_code == 403

    seite = admin.get("/einstellungen/datensicherung", headers=HTML).text
    assert "sperr-grund-admin" not in seite and 'href="/einstellungen/export"' in seite
    assert admin.get("/einstellungen/export").status_code == 200


def test_nur_lesen_gilt_fuer_jede_aendernde_adresse(neue_installation):
    """Every address of the app that changes something refuses a read-only
    account - also one that is added later. Only signing out and setting
    the own password are open to it."""
    import re

    from fastapi.routing import APIRoute

    admin = neue_installation()
    beispieldaten(admin)
    anmeldung_einrichten(admin)
    lesen = nur_lesen_konto(admin)

    erlaubt = {"/abmelden", "/passwort-setzen", "/anmelden"}
    geprueft = 0
    for route in admin.app.routes:
        if not isinstance(route, APIRoute) or not (route.methods & {"POST", "PUT", "PATCH", "DELETE"}):
            continue
        if route.path in erlaubt:
            continue
        adresse = re.sub(r"\{[^}]+\}", "1", route.path)
        for methode in sorted(route.methods & {"POST", "PUT", "PATCH", "DELETE"}):
            antwort = lesen.request(methode, adresse)
            assert antwort.status_code == 403, f"{methode} {route.path}: {antwort.status_code}"
            geprueft += 1
    assert geprueft > 40, f"nur {geprueft} ändernde Adressen gefunden - sucht der Test noch richtig?"


def test_geloeschte_sorte_nimmt_ihre_links_mit(neue_installation):
    """O-74, point 5: SQLite reuses the highest id, so a sort created after
    deleting the last one got the old links shown on its page. Also the
    start-up step removes links left behind before the fix."""
    from sqlalchemy import select

    client = neue_installation()
    # Only now: the app modules are imported freshly for each installation.
    from app.core.db import SessionLocal
    from app.core.migrationen import nacharbeiten_ausfuehren
    from app.models.product import ProductLink

    client.post("/hersteller", data={"name": "Testhersteller"})
    client.post("/materialien", data={"name": "PLA"})
    sorte = {"manufacturer_id": "1", "name": "Wegwerf", "color_name": "Grau", "material_id": "1"}
    client.post("/sorten/neu", data=sorte)
    client.post("/sorten/1/links", data={"label": "Alter Shop", "url": "https://example.com/alt"})
    assert client.post("/sorten/1/loeschen").status_code == 303

    with SessionLocal() as session:
        assert session.execute(select(ProductLink)).first() is None
    client.post("/sorten/neu", data={**sorte, "name": "Neu"})
    assert "example.com/alt" not in client.get("/sorten/1").text

    # A link left behind by an older version is removed at start-up.
    with SessionLocal() as session:
        session.add(ProductLink(product_id=99, label="", url="https://example.com/rest"))
        session.commit()
        assert nacharbeiten_ausfuehren(session)
        assert session.execute(select(ProductLink)).first() is None


def test_uhrzeiten_in_ortszeit(monkeypatch):
    """O-85: stored in UTC, shown in the time zone of the server. A fixed
    zone, so the test does not depend on the computer it runs on."""
    from datetime import datetime, timedelta, timezone

    from app.core import zeitformat

    monkeypatch.setattr(zeitformat, "ZONE", timezone(timedelta(hours=1)))
    gespeichert = datetime(2026, 11, 29, 16, 14)  # as from datetime.utcnow
    assert "17:14" in zeitformat.datum_zeit_text(gespeichert)
    # Shortly before midnight UTC it is already the next day here.
    assert zeitformat.datum_text(datetime(2026, 11, 29, 23, 30)).startswith("30")
    monkeypatch.setenv("TZ", "Gibt/Es-Nicht")
    assert zeitformat._zone() is None  # unknown name: local time, no error
