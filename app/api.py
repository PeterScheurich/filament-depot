"""API access for other programs (E-115, E-286): tokens and the first
query, the stock (for Home Assistant, A-80).

Two parts:

- The page "API-Zugang" under Einstellungen: create a token, see when it
  was last used, delete it. Independent of the login switch (E-115);
  with login on, only an admin manages tokens.
- Everything under /api/v1/ answers only with a valid token
  ("Authorization: Bearer ..."), never with a session or without one.
  The login middleware lets /api/v1/ through for that reason - the check is
  the dependency of `api_router` below, and tests/test_api.py makes sure
  no /api/ address exists outside this router.

A token is shown exactly once, when it is created; only its SHA-256 hash
is stored. Tokens are long random strings, so a slow password hash is not
needed. For now every token only reads ("schreibend" stays false): there
is no changing query yet (E-286).
"""

from __future__ import annotations

import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.bestand import bestand_zeilen
from app.core.db import get_session
from app.core.herkunft import AENDERNDE_METHODEN
from app.core.sprache import t
from app.core.templates import templates
from app.core.web import basis_adresse, ohne_browser_cache
from app.models.location import Location
from app.models.user import ApiToken
from app.modules.anmeldung.auth import admin_erforderlich

SEITE = "/einstellungen/api-zugang"
API_PRAEFIX = "/api/v1"
TOKEN_VORSILBE = "fv_"  # recognisable in a configuration file
# "Zuletzt benutzt" is written at most this often - Home Assistant asks
# every few minutes, that need not be a write each time.
NUTZUNG_GENAUIGKEIT = timedelta(minutes=5)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# --- The page "API-Zugang" ---------------------------------------------

einstellungen_router = APIRouter(dependencies=[Depends(admin_erforderlich)])


def _yaml_text(text: str) -> str:
    """A text in double quotes that YAML reads back as written - also a
    location name with quotes or a colon in it. JSON strings are valid
    YAML strings."""
    return json.dumps(text, ensure_ascii=False)


def _ha_konfiguration(request: Request, session: Session) -> str:
    """A ready-made block for Home Assistant's configuration.yaml (E-286):
    one sensor per location with its stock, one with the number of rows
    below minimum stock and their names as an attribute. The token itself
    goes into secrets.yaml (see `_ha_geheimnis`), so this block can be
    shown at any time."""
    adresse = basis_adresse(request).rstrip("/") + API_PRAEFIX + "/bestand"
    standorte = session.execute(select(Location).order_by(Location.id)).scalars().all()
    return templates.get_template("ha_konfiguration.yaml").render(
        adresse=adresse,
        standorte=[
            {"id": s.id, "sensor_name": _yaml_text(t("api.ha_sensor_bestand", standort=s.name))}
            for s in standorte
        ],
        einheit=_yaml_text(t("api.ha_einheit_rollen")),
        name_unter_mindestbestand=_yaml_text(t("api.ha_sensor_unter_mindestbestand")),
    ).strip()


def _ha_geheimnis(token: str) -> str:
    """The line for secrets.yaml - the only place the token is written."""
    return "filament_token: " + _yaml_text(f"Bearer {token}")


def _seite(request: Request, session: Session, *, neues_token: str | None = None,
           fehler: str | None = None, status_code: int = 200) -> HTMLResponse:
    tokens = session.execute(
        select(ApiToken).where(ApiToken.revoked_at.is_(None)).order_by(ApiToken.created_at)
    ).scalars().all()
    return ohne_browser_cache(templates.TemplateResponse(
        request,
        "einstellungen_api_zugang.html",
        {
            "tokens": tokens,
            "neues_token": neues_token,
            "ha_geheimnis": _ha_geheimnis(neues_token) if neues_token else None,
            "ha_konfiguration": _ha_konfiguration(request, session),
            "ha_adresse": basis_adresse(request).rstrip("/"),
            "fehler": fehler,
        },
        status_code=status_code,
    ))


@einstellungen_router.get(SEITE, response_class=HTMLResponse)
def api_zugang(request: Request, session: Session = Depends(get_session)) -> HTMLResponse:
    return _seite(request, session)


@einstellungen_router.post(SEITE, response_class=HTMLResponse)
def token_anlegen(
    request: Request, label: str = Form(""), session: Session = Depends(get_session)
) -> HTMLResponse:
    """Answers with the page itself instead of a redirect: the token is
    in it, and only now - it is not stored anywhere in plain text."""
    label = label.strip()
    if not label:
        return _seite(request, session, fehler=t("fehler.name_leer"), status_code=400)
    if len(label) > 100:
        return _seite(request, session, fehler=t("api.bezeichnung_zu_lang"), status_code=400)
    token = TOKEN_VORSILBE + secrets.token_urlsafe(32)
    session.add(ApiToken(label=label, token_hash=_hash(token), schreibend=False))
    session.commit()
    return _seite(request, session, neues_token=token)


def _umbenennen_formular(request: Request, zeile: ApiToken, name: str, fehler: str | None = None,
                         status_code: int = 200) -> HTMLResponse:
    """Renaming a token: the shared form for master data that consists
    of a name only (name_form.html, E-250). The token itself stays."""
    return templates.TemplateResponse(
        request,
        "name_form.html",
        {
            "seitentitel": t("api.umbenennen_seitentitel"),
            "titel": t("api.umbenennen_titel", name=zeile.label),
            "liste": SEITE, "liste_text": t("api.titel"),
            "aktion": f"{SEITE}/{zeile.id}/bearbeiten", "name": name, "fehler": fehler,
            "hinweis": t("api.umbenennen_hinweis"),
        },
        status_code=status_code,
    )


def _token_oder_404(session: Session, token_id: int) -> ApiToken:
    zeile = session.get(ApiToken, token_id)
    if zeile is None:
        raise HTTPException(status_code=404, detail=t("api.token_nicht_gefunden"))
    return zeile


@einstellungen_router.get(SEITE + "/{token_id}/bearbeiten", response_class=HTMLResponse)
def token_umbenennen_formular(
    token_id: int, request: Request, session: Session = Depends(get_session)
) -> HTMLResponse:
    zeile = _token_oder_404(session, token_id)
    return _umbenennen_formular(request, zeile, zeile.label)


@einstellungen_router.post(SEITE + "/{token_id}/bearbeiten")
def token_umbenennen(
    token_id: int, request: Request, name: str = Form(""), session: Session = Depends(get_session)
):
    zeile = _token_oder_404(session, token_id)
    name = name.strip()
    if not name:
        return _umbenennen_formular(request, zeile, name, t("fehler.name_leer"), 400)
    if len(name) > 100:
        return _umbenennen_formular(request, zeile, name, t("api.bezeichnung_zu_lang"), 400)
    zeile.label = name
    session.commit()
    return RedirectResponse(SEITE, status_code=303)


@einstellungen_router.post(SEITE + "/{token_id}/loeschen")
def token_loeschen(token_id: int, session: Session = Depends(get_session)) -> RedirectResponse:
    """Deleting is the way to withdraw access - asks first (E-248)."""
    zeile = session.get(ApiToken, token_id)
    if zeile is not None:
        session.delete(zeile)
        session.commit()
    return RedirectResponse(SEITE, status_code=303)


# --- The API itself ----------------------------------------------------


def token_pruefen(request: Request, session: Session = Depends(get_session)) -> ApiToken:
    """Every /api/ request: a valid token, otherwise 401 with a short
    message (JSON - the caller is a program, not a person)."""
    kopf = request.headers.get("authorization", "")
    art, _, wert = kopf.partition(" ")
    if art.lower() != "bearer" or not wert.strip():
        raise HTTPException(status_code=401, detail=t("api.token_fehlt"),
                            headers={"WWW-Authenticate": "Bearer"})
    zeile = session.execute(
        select(ApiToken).where(ApiToken.token_hash == _hash(wert.strip()), ApiToken.revoked_at.is_(None))
    ).scalar_one_or_none()
    if zeile is None:
        raise HTTPException(status_code=401, detail=t("api.token_ungueltig"),
                            headers={"WWW-Authenticate": "Bearer"})
    if request.method in AENDERNDE_METHODEN and not zeile.schreibend:
        raise HTTPException(status_code=403, detail=t("api.nur_lesend"))
    jetzt = datetime.utcnow()
    if zeile.last_used_at is None or jetzt - zeile.last_used_at > NUTZUNG_GENAUIGKEIT:
        zeile.last_used_at = jetzt
        session.commit()
    return zeile


api_router = APIRouter(prefix=API_PRAEFIX, dependencies=[Depends(token_pruefen)])


@api_router.get("/bestand")
def api_bestand(session: Session = Depends(get_session)) -> JSONResponse:
    """The stock as on the stock overview (A-80): one entry per sort and
    location, the same calculation (app/core/bestand.py). Field names in
    English, like the code - for programs, not for people."""
    zeilen = bestand_zeilen(session)
    standorte = session.execute(select(Location).order_by(Location.id)).scalars().all()
    je_standort = {s.id: {"id": s.id, "name": s.name, "stock": 0, "below_minimum": 0} for s in standorte}
    eintraege = []
    unter = []
    for zeile in zeilen:
        produkt, standort = zeile["product"], zeile["location"]
        detail = produkt.filament_detail
        # Packed rolls only (E-308) - decided in app/core/bestand.py.
        unter_mindestbestand = zeile["below_minimum"]
        eintraege.append({
            "product_id": produkt.id,
            "manufacturer": produkt.manufacturer.name,
            "name": produkt.name,
            "color": produkt.color_name,
            "color_hex": produkt.color_hex,
            "material": detail.material.name if detail else None,
            "location_id": standort.id,
            "location": standort.name,
            "stock": zeile["stock"],
            "packed": zeile["packed"],
            "opened": zeile["opened"],
            "minimum_stock": zeile["minimum_stock"],
            "reorder_quantity": zeile["reorder_quantity"],
            "below_minimum": unter_mindestbestand,
        })
        je_standort[standort.id]["stock"] += zeile["stock"]
        if unter_mindestbestand:
            je_standort[standort.id]["below_minimum"] += 1
            unter.append(f"{produkt.anzeigename} ({standort.name})")
    return JSONResponse({
        "version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "locations": list(je_standort.values()),
        "below_minimum_total": len(unter),
        "below_minimum": unter,
        "items": eintraege,
    })
