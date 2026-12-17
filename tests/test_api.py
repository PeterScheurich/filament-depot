"""API access (E-115, E-286): tokens on the page "API-Zugang", the query
/api/v1/bestand only with a valid token, and the ready-made block for
Home Assistant that really reads the numbers from the answer."""

from __future__ import annotations

import re
from html import unescape

import yaml
from jinja2 import Environment

from seiten import ADMIN, HTML, NEUES_KONTO, anmelden, anmeldung_einrichten, beispieldaten
from test_absicherung import zweiter_browser

SEITE = "/einstellungen/api-zugang"


def token_anlegen(client, label: str = "Home Assistant") -> tuple[str, str]:
    """Create a token; returns it and the page that showed it."""
    antwort = client.post(SEITE, data={"label": label}, headers=HTML)
    assert antwort.status_code == 200, antwort.text[:300]
    token = re.search(r'id="token-wert" value="([^"]+)"', antwort.text).group(1)
    return token, antwort.text


def bestand(client, token: str | None):
    kopf = {"Authorization": f"Bearer {token}"} if token else {}
    return client.get("/api/v1/bestand", headers=kopf)


def test_token_anlegen_benutzen_und_loeschen(neue_installation):
    client = neue_installation()
    beispieldaten(client)  # has token 1 already
    token, seite = token_anlegen(client, "Werkstatt-Tablet")
    assert token.startswith("fv_") and "Nur jetzt sichtbar" in seite
    assert f'filament_token: &#34;Bearer {token}&#34;' in seite or f'filament_token: "Bearer {token}"' in unescape(seite)
    # Stored only as a hash; opening the page again does not show it.
    from app.core.db import SessionLocal
    from app.models.user import ApiToken
    with SessionLocal() as session:
        zeilen = session.query(ApiToken).all()
        assert len(zeilen) == 2 and all(token not in (z.token_hash, z.label) for z in zeilen)
        assert zeilen[1].last_used_at is None and not zeilen[1].schreibend
    liste = client.get(SEITE, headers=HTML).text
    assert token not in liste and "Werkstatt-Tablet" in liste and "noch nie" in liste

    assert bestand(client, None).status_code == 401
    assert bestand(client, "fv_falsch").status_code == 401
    assert "Token fehlt" in bestand(client, None).json()["detail"]
    antwort = bestand(client, token)
    assert antwort.status_code == 200
    daten = antwort.json()
    # As on the stock overview: location 1 has rolls 2 and 3 of sort 1
    # (minimum 5), location 2 roll 4.
    standorte = {s["name"]: s for s in daten["locations"]}
    assert standorte["Werkstatt"]["stock"] == 2 and standorte["Werkstatt"]["below_minimum"] == 1
    assert standorte["Keller"]["stock"] == 1
    assert daten["below_minimum_total"] == 1
    assert daten["below_minimum"] == ["Testhersteller PLA Basic, Signalrot (Werkstatt)"]
    zeile = next(e for e in daten["items"] if e["product_id"] == 1)
    assert zeile["stock"] == 2 and zeile["minimum_stock"] == 5 and zeile["material"] == "PLA"
    # One of the two is opened: it counts towards the stock, not towards
    # the minimum stock (E-308).
    assert zeile["packed"] == 1 and zeile["opened"] == 1
    assert "noch nie" not in client.get(SEITE, headers=HTML).text.split("Werkstatt-Tablet", 1)[1].split("</tr>", 1)[0]

    # Renaming changes only the name; the token keeps working.
    assert client.get(f"{SEITE}/2/bearbeiten", headers=HTML).status_code == 200
    assert client.post(f"{SEITE}/2/bearbeiten", data={"name": " "}, headers=HTML).status_code == 400
    assert client.post(f"{SEITE}/2/bearbeiten", data={"name": "Tablet Küche"}).status_code == 303
    assert "Tablet Küche" in client.get(SEITE, headers=HTML).text
    assert bestand(client, token).status_code == 200
    assert client.get(f"{SEITE}/99/bearbeiten", headers=HTML).status_code == 404

    # Deleting withdraws access at once.
    assert client.post(f"{SEITE}/2/loeschen").status_code == 303
    assert bestand(client, token).status_code == 401


def test_fehlerfaelle_beim_anlegen(neue_installation):
    client = neue_installation()
    leer = client.post(SEITE, data={"label": "  "}, headers=HTML)
    assert leer.status_code == 400 and 'class="error-hint"' in leer.text
    lang = client.post(SEITE, data={"label": "x" * 101}, headers=HTML)
    assert lang.status_code == 400 and "höchstens 100 Zeichen" in lang.text


def test_mit_anmeldung_token_statt_konto_und_nur_admin_verwaltet(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    anmeldung_einrichten(client)  # logged in as admin
    token, _ = token_anlegen(client)
    # A program without any session: the token is enough, the pages stay closed.
    programm = zweiter_browser(client)
    assert bestand(programm, token).status_code == 200
    assert programm.get("/", headers={"Authorization": f"Bearer {token}"}).status_code == 303  # to the login
    assert bestand(programm, None).status_code == 401
    assert programm.get("/api/produkte").status_code == 303  # a helper of the pages: login
    # Another account (not admin) may not manage tokens.
    konto = zweiter_browser(client)
    anmelden(konto, NEUES_KONTO)
    konto.post("/passwort-setzen", data={"neues_passwort": "eigenes-1", "passwort_wiederholen": "eigenes-1"})
    assert konto.get(SEITE, headers=HTML).status_code == 403
    assert konto.post(SEITE, data={"label": "heimlich"}).status_code == 403


def test_jede_api_adresse_prueft_ein_token():
    """The login middleware lets /api/v1/ through - only safe as long as
    every address there sits behind the token check (E-286). The pages'
    own helpers under /api/ (without v1) stay behind the login."""
    from app.api import token_pruefen
    from app.main import app

    api_routen = [r for r in app.routes if getattr(r, "path", "").startswith("/api/v1/")]
    assert api_routen
    for route in api_routen:
        abhaengigkeiten = {d.call for d in route.dependant.dependencies}
        assert token_pruefen in abhaengigkeiten, route.path


class _MitSecret(yaml.SafeLoader):
    pass


_MitSecret.add_constructor("!secret", lambda loader, node: f"<secret {loader.construct_scalar(node)}>")


def test_home_assistant_block_liest_die_zahlen(neue_installation):
    """The block is valid YAML, and its templates - rendered like Home
    Assistant does, with value_json - give the numbers of the answer."""
    client = neue_installation()
    beispieldaten(client)
    client.post("/standorte", data={"name": 'Halle "Nord": oben'})  # quotes and colon
    token, seite = token_anlegen(client)
    block = unescape(re.search(r'<textarea id="ha-konfiguration"[^>]*>(.*?)</textarea>', seite, re.S).group(1))
    konfiguration = yaml.load(block, Loader=_MitSecret)
    rest = konfiguration["rest"][0]
    assert rest["resource"].endswith("/api/v1/bestand")
    assert rest["headers"]["Authorization"] == "<secret filament_token>"
    daten = bestand(client, token).json()
    umgebung = Environment()
    werte = {
        sensor["name"]: umgebung.from_string(sensor["value_template"]).render(value_json=daten)
        for sensor in rest["sensor"]
    }
    assert werte == {
        "Filament-Bestand Werkstatt": "2",
        "Filament-Bestand Keller": "1",
        'Filament-Bestand Halle "Nord": oben': "0",
        "Filament unter Mindestbestand": "1",
    }
