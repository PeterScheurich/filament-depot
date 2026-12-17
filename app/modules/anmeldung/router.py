"""Routes of the login module (E-111 to E-117, E-137 to E-140):
login/logout, forced password setting, user and session management,
the switch itself."""

from __future__ import annotations

from datetime import datetime
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.sprache import t
from app.core.db import get_session
from app.core.module_flags import modul_setzen
from app.core.passwords import passwort_hashen, passwort_pruefen
from app.core.templates import templates
from app.core.web import anfrage_schema, hole_oder_404
from app.models.settings import AppSettings
from app.models.user import SITZUNG_TAGE_OHNE_NUTZUNG, Rolle, User, UserSession
from app.modules.anmeldung.auth import (
    SITZUNGS_COOKIE,
    admin_erforderlich,
    aktueller_benutzer,
    nur_admin,
    sitzung_anlegen,
    sitzungen_beenden,
)

router = APIRouter()


def _sicheres_weiter_ziel(weiter: str | None) -> str:
    """Only a path on the same site, never a foreign address."""
    if weiter and weiter.startswith("/") and not weiter.startswith("//"):
        return weiter
    return "/"


def _get_user_or_404(session: Session, user_id: int) -> User:
    user = hole_oder_404(session, User, user_id, t("modul.anmeldung.fehler.benutzer_nicht_gefunden"))
    return user


@router.get("/anmelden", response_class=HTMLResponse)
def anmelden_formular(
    request: Request,
    weiter: str = Query(default="/"),
    fehler: str = "",
    session: Session = Depends(get_session),
    benutzer: User | None = Depends(aktueller_benutzer),
) -> HTMLResponse:
    if benutzer is not None:
        return RedirectResponse(_sicheres_weiter_ziel(weiter), status_code=303)
    return templates.TemplateResponse(
        request,
        "anmeldung_login.html",
        {"weiter": _sicheres_weiter_ziel(weiter), "fehler": fehler or None},
    )


@router.post("/anmelden", response_class=HTMLResponse)
def anmelden(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    weiter: str = Form(default="/"),
    session: Session = Depends(get_session),
) -> HTMLResponse:
    weiter = _sicheres_weiter_ziel(weiter)
    user = session.execute(
        select(User).where(func.lower(User.username) == username.strip().lower())
    ).scalar_one_or_none()
    if user is None or not user.aktiv or not passwort_pruefen(password, user.password_hash):
        return templates.TemplateResponse(
            request,
            "anmeldung_login.html",
            {"weiter": weiter, "fehler": t("modul.anmeldung.fehler.anmeldung_falsch")},
            status_code=401,
        )
    token = sitzung_anlegen(session, user, request.headers.get("user-agent"))
    ziel = "/passwort-setzen" if user.muss_passwort_aendern else weiter
    antwort = RedirectResponse(ziel, status_code=303)
    antwort.set_cookie(
        SITZUNGS_COOKIE,
        token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 365,
        # Reached via https, the cookie is never sent over plain http
        # (O-74). Without https (first steps in the home network) it has
        # to work without, otherwise nobody could sign in.
        secure=anfrage_schema(request) == "https",
    )
    return antwort


@router.post("/abmelden")
def abmelden(
    request: Request, session: Session = Depends(get_session)
) -> RedirectResponse:
    token = request.cookies.get(SITZUNGS_COOKIE)
    if token:
        zeile = session.execute(
            select(UserSession).where(UserSession.token == token)
        ).scalar_one_or_none()
        if zeile is not None:
            zeile.revoked_at = datetime.utcnow()
            session.commit()
    antwort = RedirectResponse("/anmelden", status_code=303)
    antwort.delete_cookie(SITZUNGS_COOKIE)
    return antwort


@router.get("/passwort-setzen", response_class=HTMLResponse)
def passwort_setzen_formular(
    request: Request,
    fehler: str = "",
    benutzer: User | None = Depends(aktueller_benutzer),
) -> HTMLResponse:
    if benutzer is None:
        return RedirectResponse("/anmelden", status_code=303)
    return templates.TemplateResponse(
        request, "anmeldung_passwort_setzen.html", {"fehler": fehler or None}
    )


@router.post("/passwort-setzen", response_class=HTMLResponse)
def passwort_setzen(
    request: Request,
    neues_passwort: str = Form(...),
    passwort_wiederholen: str = Form(...),
    session: Session = Depends(get_session),
    benutzer: User | None = Depends(aktueller_benutzer),
) -> HTMLResponse:
    if benutzer is None:
        return RedirectResponse("/anmelden", status_code=303)
    if not neues_passwort or neues_passwort != passwort_wiederholen:
        return templates.TemplateResponse(
            request,
            "anmeldung_passwort_setzen.html",
            {"fehler": t("modul.anmeldung.fehler.ungleich")},
            status_code=400,
        )
    benutzer.password_hash = passwort_hashen(neues_passwort)
    benutzer.muss_passwort_aendern = False
    # Other devices signed in with the old password are signed out; this
    # device stays signed in.
    sitzungen_beenden(session, benutzer.id, ausser_token=request.cookies.get(SITZUNGS_COOKIE))
    session.commit()
    return RedirectResponse("/", status_code=303)


# --- The switch itself (E-111/E-114) ---------------------------------

ANMELDUNG_SEITE = "/einstellungen/anmeldung"


@router.get(ANMELDUNG_SEITE, response_class=HTMLResponse)
def anmeldung_einstellungen(
    request: Request, fehler: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    """Own settings subpage for the login (E-149). Whoever opens it
    without admin rights only sees a notice - the switches themselves
    additionally secure themselves on the server."""
    einstellungen = session.get(AppSettings, 1)
    hat_admin = session.execute(
        select(User.id).where(User.rolle == Rolle.ADMIN)
    ).first() is not None
    return templates.TemplateResponse(
        request,
        "einstellungen_anmeldung.html",
        {
            "fehler": fehler or None,
            "qr_tag_ohne_anmeldung": einstellungen.qr_tag_ohne_anmeldung if einstellungen else False,
            "hat_admin": hat_admin,
        },
    )


@router.post("/einstellungen/anmeldung/aktivieren")
def anmeldung_aktivieren(
    request: Request,
    username: str = Form(default=""),
    password: str = Form(default=""),
    passwort_wiederholen: str = Form(default=""),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    """The first activation creates the first admin account (E-114) - on
    a repeated activation (accounts already exist) the switch alone is
    enough."""
    hat_admin = session.execute(
        select(User.id).where(User.rolle == Rolle.ADMIN)
    ).first() is not None
    if not hat_admin:
        if not username.strip() or not password or password != passwort_wiederholen:
            return RedirectResponse(
                f"{ANMELDUNG_SEITE}?fehler={quote(t("modul.anmeldung.fehler.erstes_konto"))}",
                status_code=303,
            )
        session.add(
            User(
                username=username.strip(),
                password_hash=passwort_hashen(password),
                rolle=Rolle.ADMIN,
                muss_passwort_aendern=False,
            )
        )
    modul_setzen(session, "anmeldung", True)
    session.commit()
    return RedirectResponse(ANMELDUNG_SEITE, status_code=303)


@router.post("/einstellungen/anmeldung/deaktivieren")
def anmeldung_deaktivieren(
    password: str = Form(...),
    session: Session = Depends(get_session),
    admin: User | None = Depends(admin_erforderlich),
) -> RedirectResponse:
    """Only by an admin who enters the password again (E-114)."""
    if admin is None or not passwort_pruefen(password, admin.password_hash):
        return RedirectResponse(
            f"{ANMELDUNG_SEITE}?fehler={quote(t("modul.anmeldung.fehler.kennwort_falsch"))}",
            status_code=303,
        )
    modul_setzen(session, "anmeldung", False)
    session.commit()
    return RedirectResponse(ANMELDUNG_SEITE, status_code=303)


@router.post("/einstellungen/anmeldung/qr-tag")
def qr_tag_schalter(
    erlaubt: bool = Form(default=False),
    session: Session = Depends(get_session),
    admin: User | None = Depends(admin_erforderlich),
) -> RedirectResponse:
    einstellungen = session.get(AppSettings, 1)
    einstellungen.qr_tag_ohne_anmeldung = erlaubt
    session.commit()
    return RedirectResponse(ANMELDUNG_SEITE, status_code=303)


# --- User management (E-139: deliberately simple) ---------------------

@router.get("/einstellungen/benutzer", response_class=HTMLResponse)
def benutzer_liste(
    request: Request,
    fehler: str = "",
    session: Session = Depends(get_session),
    admin: User = Depends(nur_admin),
) -> HTMLResponse:
    benutzer = session.execute(select(User).order_by(func.lower(User.username))).scalars().all()
    return templates.TemplateResponse(
        request,
        "benutzer.html",
        {"benutzer_liste": benutzer, "rollen": list(Rolle), "fehler": fehler or None},
    )


@router.post("/einstellungen/benutzer")
def benutzer_anlegen(
    username: str = Form(...),
    password: str = Form(...),
    rolle: str = Form(...),
    session: Session = Depends(get_session),
    admin: User = Depends(nur_admin),
) -> RedirectResponse:
    username = username.strip()
    vorhanden = session.execute(
        select(User.id).where(func.lower(User.username) == username.lower())
    ).first()
    if not username or not password or vorhanden is not None:
        meldung = "Benutzername fehlt/ist schon vergeben, oder kein Kennwort gesetzt."
        return RedirectResponse(f"/einstellungen/benutzer?fehler={quote(meldung)}", status_code=303)
    session.add(
        User(
            username=username,
            password_hash=passwort_hashen(password),
            rolle=Rolle(rolle),
            muss_passwort_aendern=True,
        )
    )
    session.commit()
    return RedirectResponse("/einstellungen/benutzer", status_code=303)


@router.get("/einstellungen/benutzer/{user_id}/bearbeiten", response_class=HTMLResponse)
def benutzer_bearbeiten_formular(
    user_id: int,
    request: Request,
    session: Session = Depends(get_session),
    admin: User = Depends(nur_admin),
) -> HTMLResponse:
    benutzer = _get_user_or_404(session, user_id)
    return templates.TemplateResponse(
        request, "benutzer_bearbeiten.html", {"benutzer": benutzer, "rollen": list(Rolle)}
    )


@router.post("/einstellungen/benutzer/{user_id}/bearbeiten")
def benutzer_bearbeiten(
    user_id: int,
    rolle: str = Form(...),
    aktiv: bool = Form(default=False),
    session: Session = Depends(get_session),
    admin: User = Depends(nur_admin),
) -> RedirectResponse:
    benutzer = _get_user_or_404(session, user_id)
    if benutzer.rolle == Rolle.ADMIN and (Rolle(rolle) != Rolle.ADMIN or not aktiv):
        andere_admins = session.execute(
            select(func.count(User.id)).where(User.rolle == Rolle.ADMIN, User.id != user_id, User.aktiv.is_(True))
        ).scalar_one()
        if andere_admins == 0:
            return RedirectResponse(
                f"/einstellungen/benutzer?fehler={quote('Letztes Admin-Konto kann nicht entmachtet/deaktiviert werden.')}",
                status_code=303,
            )
    benutzer.rolle = Rolle(rolle)
    benutzer.aktiv = aktiv
    session.commit()
    return RedirectResponse("/einstellungen/benutzer", status_code=303)


@router.post("/einstellungen/benutzer/{user_id}/passwort-zuruecksetzen")
def benutzer_passwort_zuruecksetzen(
    request: Request,
    user_id: int,
    neues_passwort: str = Form(...),
    session: Session = Depends(get_session),
    admin: User = Depends(nur_admin),
) -> RedirectResponse:
    """An admin sets a new (temporary) password; the user has to replace
    it themselves at the next login (E-137)."""
    benutzer = _get_user_or_404(session, user_id)
    benutzer.password_hash = passwort_hashen(neues_passwort)
    benutzer.muss_passwort_aendern = True
    # A reset is the answer to "someone else may know the password": every
    # device of this account is signed out (O-74). An admin resetting the
    # own password keeps the session in use.
    sitzungen_beenden(
        session,
        benutzer.id,
        ausser_token=request.cookies.get(SITZUNGS_COOKIE) if benutzer.id == admin.id else None,
    )
    session.commit()
    return RedirectResponse("/einstellungen/benutzer", status_code=303)


@router.post("/einstellungen/benutzer/{user_id}/loeschen")
def benutzer_loeschen(
    user_id: int,
    session: Session = Depends(get_session),
    admin: User = Depends(nur_admin),
) -> RedirectResponse:
    benutzer = _get_user_or_404(session, user_id)
    if benutzer.rolle == Rolle.ADMIN:
        andere_admins = session.execute(
            select(func.count(User.id)).where(User.rolle == Rolle.ADMIN, User.id != user_id, User.aktiv.is_(True))
        ).scalar_one()
        if andere_admins == 0:
            return RedirectResponse(
                f"/einstellungen/benutzer?fehler={quote(t("modul.anmeldung.fehler.letzter_admin"))}",
                status_code=303,
            )
    for zeile in session.execute(select(UserSession).where(UserSession.user_id == user_id)).scalars().all():
        session.delete(zeile)
    session.delete(benutzer)
    session.commit()
    return RedirectResponse("/einstellungen/benutzer", status_code=303)


# --- Sessions (E-140: show everything) --------------------------------

@router.get("/einstellungen/sitzungen", response_class=HTMLResponse)
def sitzungen_liste(
    request: Request,
    session: Session = Depends(get_session),
    admin: User = Depends(nur_admin),
) -> HTMLResponse:
    sitzungen = session.execute(
        select(UserSession).join(User).order_by(UserSession.last_used_at.desc())
    ).scalars().all()
    return templates.TemplateResponse(
        request,
        "sitzungen.html",
        {"sitzungen": sitzungen, "tage_ohne_nutzung": SITZUNG_TAGE_OHNE_NUTZUNG},
    )


@router.post("/einstellungen/sitzungen/{sitzung_id}/widerrufen")
def sitzung_widerrufen(
    sitzung_id: int,
    session: Session = Depends(get_session),
    admin: User = Depends(nur_admin),
) -> RedirectResponse:
    zeile = session.get(UserSession, sitzung_id)
    if zeile is not None and zeile.revoked_at is None:
        zeile.revoked_at = datetime.utcnow()
        session.commit()
    return RedirectResponse("/einstellungen/sitzungen", status_code=303)
