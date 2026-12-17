"""Small helpers for answering requests, shared by app/main.py and the
routers of the modules (which cannot import from app/main.py)."""

from __future__ import annotations

from typing import TypeVar

from fastapi import HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

M = TypeVar("M")


def hole_oder_404(session: Session, modell: type[M], eintrag_id: int, meldung: str) -> M:
    """The entry with this id, or the error page "not found" with
    `meldung` - one place for what every edit page needs first (O-92).
    The caller passes the message as t("...") so the key stays visible
    in the source (tests/test_sprache.py)."""
    eintrag = session.get(modell, eintrag_id)
    if eintrag is None:
        raise HTTPException(status_code=404, detail=meldung)
    return eintrag


def redirect_with_error(path: str, message: str) -> RedirectResponse:
    """Instead of silently doing nothing (feedback 2026-11-13: creating a
    duplicate showed no error message), explain visibly why an action was
    not carried out."""
    from urllib.parse import quote

    return RedirectResponse(f"{path}?fehler={quote(message)}", status_code=303)


# Pages that belong to a menu entry without living below its address
# (E-267). Everything else is found by the beginning of its address.
_MENUE_BEREICH = {
    "/rollen/neu": "/wareneingang",
    "/rollen/erfasst": "/wareneingang",
    "/katalog": "/wareneingang",
    "/bestand-zusammenfassung": "/",
    "/sorten": "/",
    "/standorte": "/einstellungen",
    "/lager": "/einstellungen",
    "/materialien": "/einstellungen",
    "/spulentypen": "/einstellungen",
    "/hersteller": "/einstellungen",
}


def menue_bereich(pfad: str, menue_adressen: list[str]) -> str | None:
    """The address of the menu entry in whose area the page `pfad` lies,
    so the menu can mark it (E-267). `menue_adressen` are the entries
    shown; None for a page outside all of them (login)."""

    def unterhalb(adresse: str) -> bool:
        return pfad == adresse or pfad.startswith(adresse + "/")

    if pfad == "/":
        return "/"
    kandidaten = {adresse: adresse for adresse in menue_adressen if adresse != "/"}
    kandidaten.update(_MENUE_BEREICH)
    # the longest address that fits decides: /rollen/neu before /rollen
    for adresse in sorted(kandidaten, key=len, reverse=True):
        if unterhalb(adresse):
            return kandidaten[adresse]
    return None


def zurueck_ziel(wert: str | None) -> str | None:
    """Only allow real, internal paths as a return target - otherwise the
    passed-through `zurueck` parameter would be an open redirect (A-0,
    feedback from Peter, 2026-11-25: to always be able to get back from
    an action to the calling page, starting with the connector)."""
    if not wert or not wert.startswith("/") or wert.startswith("//") or "://" in wert:
        return None
    return wert


def weiter_zur_rollenerfassung(weiter: str | None) -> str | None:
    """Where to go after a new sort was saved, when it was started from
    "Rolle erfassen" (E-292) - directly or through the catalog: back to
    that form, with its own settings (location, inventory). Only that
    page - never an arbitrary address."""
    if weiter and (weiter == "/rollen/neu" or weiter.startswith("/rollen/neu?")):
        return weiter
    return None


def ohne_browser_cache(antwort: HTMLResponse) -> HTMLResponse:
    """Prevents the browser from showing an outdated, cached version.
    Originally only set for /hilfe (E-147: a step that had just been done
    still looked open after "Back") - now also for every page with the
    manufacturer/material/sort refresh (E-149, E-154, E-163), since "I
    have to click twice" (feedback from Peter, 2026-11-25) could be
    traced back to an old version of the page itself cached in the
    browser - not a new program error, but without this header even a
    browser restart is not reliably enough."""
    antwort.headers["Cache-Control"] = "no-store"
    return antwort


def anfrage_schema(request: Request) -> str:
    """Returns "https" or "http", as the browser used it. Behind the
    reverse proxy (E-25) the app itself is reached by plain http; the
    proxy passes the original scheme in "X-Forwarded-Proto"."""
    weitergereicht = request.headers.get("x-forwarded-proto", "")
    return weitergereicht.split(",")[0].strip() or request.url.scheme


def basis_adresse(request: Request) -> str:
    """Address of the app as the browser sees it, with a trailing slash –
    for links that leave the app (QR code on a label, NFC tag)."""
    return str(request.base_url.replace(scheme=anfrage_schema(request)))


class DateiZuGross(ValueError):
    """An uploaded file is larger than the page accepts."""


async def datei_begrenzt_lesen(datei: UploadFile, hoechstens_mb: int) -> bytes:
    """Reads an uploaded file, but never more than the limit into memory
    (O-74). Raises DateiZuGross instead. Note: the web server has already
    received the file at this point – a limit for the request itself
    belongs into the reverse proxy."""
    grenze = hoechstens_mb * 1024 * 1024
    if datei.size is not None and datei.size > grenze:
        raise DateiZuGross()
    inhalt = await datei.read(grenze + 1)
    if len(inhalt) > grenze:
        raise DateiZuGross()
    return inhalt
