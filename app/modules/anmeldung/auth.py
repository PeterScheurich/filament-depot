"""Session and permission helper functions for the login module.

The actual enforcement (who may reach a route at all) is done by the
middleware (middleware.py) for the whole app in one place, instead of
securing every route one by one - a small, manageable scope of change
instead of a huge, hard-to-check pass through every existing route.
Admin-only areas (users, sessions, modules, login switch) additionally
secure themselves with `admin_erforderlich`.
"""

from __future__ import annotations

import secrets
from datetime import datetime

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.herkunft import AENDERNDE_METHODEN
from app.core.module_flags import modul_aktiv
from app.core.sprache import t
from app.models.user import Rolle, User, UserSession

SITZUNGS_COOKIE = "anmeldung_sitzung"


def login_ist_aktiv(session: Session) -> bool:
    return modul_aktiv(session, "anmeldung")


def sitzung_anlegen(session: Session, user: User, user_agent: str | None) -> str:
    """Neue Sitzung (E-116: bleibt bestehen, bis abgemeldet/widerrufen)."""
    token = secrets.token_urlsafe(32)
    session.add(
        UserSession(
            user_id=user.id,
            token=token,
            user_agent=(user_agent or "")[:300] or None,
        )
    )
    session.commit()
    return token


def sitzungen_beenden(session: Session, user_id: int, ausser_token: str | None = None) -> None:
    """Ends every open session of an account, optionally except the one
    in use right now. After a new password nobody may stay signed in with
    the old one (O-74). The caller commits."""
    for zeile in session.execute(
        select(UserSession).where(
            UserSession.user_id == user_id, UserSession.revoked_at.is_(None)
        )
    ).scalars():
        if zeile.token != ausser_token:
            zeile.revoked_at = datetime.utcnow()


def _aktive_sitzung(session: Session, token: str) -> UserSession | None:
    zeile = session.execute(
        select(UserSession).where(
            UserSession.token == token, UserSession.revoked_at.is_(None)
        )
    ).scalar_one_or_none()
    if zeile is None or zeile.ist_abgelaufen:
        return None
    zeile.last_used_at = datetime.utcnow()
    session.commit()
    return zeile


def aktueller_benutzer(
    request: Request, session: Session = Depends(get_session)
) -> User | None:
    """The signed-in user, if login is active AND a valid session exists -
    otherwise None (also when login is switched off entirely)."""
    if not login_ist_aktiv(session):
        return None
    token = request.cookies.get(SITZUNGS_COOKIE)
    if not token:
        return None
    zeile = _aktive_sitzung(session, token)
    if zeile is None or not zeile.user.aktiv:
        return None
    return zeile.user


# What an account with the role "Nur lesen" sends itself: it has to be
# able to sign out and to set its own password.
FUER_NUR_LESEN_OFFEN = {"/abmelden", "/passwort-setzen"}


def nur_lesen_sperre(
    request: Request, benutzer: User | None = Depends(aktueller_benutzer)
) -> None:
    """An account with the role "Nur lesen" changes nothing (E-117).

    Enforced in one place for every address of the app (E-237), by the
    kind of request instead of route by route: reading never changes
    anything in this app, only the changing methods do. So an address
    added later is covered without anybody having to think of it.
    Without a signed-in account (login off, or the access by QR code/tag
    without login, E-138) nothing is restricted here."""
    if (
        benutzer is not None
        and benutzer.rolle == Rolle.NUR_LESEN
        and request.method in AENDERNDE_METHODEN
        and request.url.path not in FUER_NUR_LESEN_OFFEN
    ):
        raise HTTPException(status_code=403, detail=t("modul.anmeldung.fehler.nur_lesen"))


def admin_erforderlich(
    session: Session = Depends(get_session),
    benutzer: User | None = Depends(aktueller_benutzer),
) -> User | None:
    """For the module switch and the login/QR-tag switch - on the server,
    independent of hiding things in the interface. Without active login
    there is no restriction (otherwise nobody could switch modules any
    more while login is off - existing, unchanged behavior for the vast
    majority of installations)."""
    if not login_ist_aktiv(session):
        return None
    if benutzer is None or benutzer.rolle != Rolle.ADMIN:
        raise HTTPException(status_code=403, detail=t("modul.anmeldung.fehler.nur_admin"))
    return benutzer


def nur_admin(
    benutzer: User | None = Depends(aktueller_benutzer),
) -> User:
    """For user/session management (E-117): always requires a signed-in
    admin, unlike `admin_erforderlich` it does not let anyone through when
    login is switched off - these pages are meaningless without login
    anyway, but should not be openly reachable then either (same
    principle as for switched-off modules)."""
    if benutzer is None or benutzer.rolle != Rolle.ADMIN:
        raise HTTPException(status_code=403, detail=t("modul.anmeldung.fehler.nur_admin"))
    return benutzer
