"""Enforces login for the whole app in one place, instead of securing
every existing route one by one (smaller, manageable scope of change).
Without active login (default state, E-111) it has no effect at all -
every request passes through unchanged.
"""

from __future__ import annotations

import re
from urllib.parse import quote

from fastapi.responses import RedirectResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.db import SessionLocal
from app.core.module_flags import modul_aktiv
from app.models.settings import AppSettings
from app.modules.anmeldung.auth import SITZUNGS_COOKIE, _aktive_sitzung

# "/healthz" only answers "ok" – monitoring (docker, reverse proxy) has to
# reach it without an account (O-74).
_OEFFENTLICHE_PFADE = {"/anmelden", "/abmelden", "/passwort-setzen", "/favicon.ico", "/healthz"}
# "/api/v1/": programs log in with a token instead of a session. Every
# address there checks its token itself (app/api.py, api_router); a test
# makes sure there is no /api/v1/ address outside that router (E-286).
# Not "/api/" as a whole: the pages' own helpers (/api/produkte,
# /api/katalog-farben, ...) stay behind the login.
_OEFFENTLICHE_PRAEFIXE = ("/static/", "/api/v1/")
_ROLLEN_PFAD = re.compile(r"^/rollen/(\d+)(/|$)")
# Deleting a roll is the one action on the roll page that cannot be taken
# back or corrected. It always needs a login, even when access via QR
# code/tag is allowed without one (E-211).
_ROLLE_LOESCHEN_PFAD = re.compile(r"^/rollen/\d+/loeschen/?$")


def _oeffentlich(pfad: str) -> bool:
    return pfad in _OEFFENTLICHE_PFADE or pfad.startswith(_OEFFENTLICHE_PRAEFIXE)


def _ohne_anmeldung_erlaubt(pfad: str) -> bool:
    """Roll pages and their actions (E-138), except deleting (E-211)."""
    return bool(_ROLLEN_PFAD.match(pfad)) and not _ROLLE_LOESCHEN_PFAD.match(pfad)


def _weiter_ziel(request: Request) -> str:
    """Only a path on the same site, never a foreign address (otherwise an
    open redirect target would be possible via the `weiter` parameter).

    After the login the browser opens this address with GET. A form that
    was sent (POST) cannot be repeated that way - it would end in "not
    callable like this". So for those the way leads back to the page the
    action belongs to: the roll, otherwise the stock overview."""
    pfad = request.url.path
    if request.method not in ("GET", "HEAD"):
        rolle = _ROLLEN_PFAD.match(pfad)
        return f"/rollen/{rolle.group(1)}" if rolle else "/"
    if request.url.query:
        pfad += f"?{request.url.query}"
    return quote(pfad, safe="/?=&")


class AnmeldungMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        pfad = request.url.path
        with SessionLocal() as session:
            if not modul_aktiv(session, "anmeldung"):
                return await call_next(request)
            einstellungen = session.get(AppSettings, 1)

            if _oeffentlich(pfad):
                return await call_next(request)

            if (
                einstellungen is not None
                and einstellungen.qr_tag_ohne_anmeldung
                and _ohne_anmeldung_erlaubt(pfad)
            ):
                return await call_next(request)

            token = request.cookies.get(SITZUNGS_COOKIE)
            sitzung = _aktive_sitzung(session, token) if token else None
            benutzer = sitzung.user if sitzung and sitzung.user.aktiv else None

            if benutzer is None:
                return RedirectResponse(
                    f"/anmelden?weiter={_weiter_ziel(request)}", status_code=303
                )

            if benutzer.muss_passwort_aendern and pfad != "/passwort-setzen":
                return RedirectResponse("/passwort-setzen", status_code=303)

        return await call_next(request)
