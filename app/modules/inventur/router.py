"""Pages of the module "Inventur" (A-72 to A-74, E-275).

While a check runs, every roll whose page is opened counts as found: the
roll page calls /inventur/fund by script (never on merely loading the
page, so looking changes nothing and an account that may only read stays
locked out, E-237). With the NFC module on, the inventory page can
also read tags itself (/inventur/tag, E-278). Rolls without tag or
label are confirmed by hand on the inventory page (A-73). At the end the person decides about every roll
that was not found or is booked elsewhere (A-74) - nothing happens by
itself.

Whether the module is on is not checked here; the core blocks every
address of a module that is off (app/main.py, _modul_sperre).
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core import verlauf
from app.core.db import get_session
from app.core.lager import standard_lager
from app.core.module_flags import modul_aktiv
from app.core.rollen import rolle_oder_404
from app.core.sprache import t
from app.core.templates import templates
from app.core.web import ohne_browser_cache, redirect_with_error
from app.models import Item, Location, Storage
from app.models.inventur import InventoryCheck, InventoryFind
from app.models.item import Status
from app.modules.nfc.tags import gelesenen_tag_aufloesen
from app.modules.inventur.stand import auswerten, gehoert_dazu, laufende, letzte, ort_der_rolle, zaehlen
from app.core.auswahl import nach_name

router = APIRouter()
SEITE = "/inventur"


def _will_json(request: Request) -> bool:
    return "application/json" in request.headers.get("accept", "")


@router.get(SEITE, response_class=HTMLResponse)
def inventur_seite(request: Request, fehler: str = "", session: Session = Depends(get_session)) -> HTMLResponse:
    pruefung = laufende(session)
    standorte = nach_name(session, Location)
    return ohne_browser_cache(templates.TemplateResponse(
        request,
        "inventur.html",
        {
            "pruefung": pruefung,
            "ziele": _umlagerziele(session, pruefung, standorte) if pruefung else [],
            "ort_der_rolle": ort_der_rolle,
            "auswertung": auswerten(session, pruefung) if pruefung else None,
            "standorte": standorte,
            "letzte_je_standort": {standort.id: letzte(session, standort.id) for standort in standorte},
            "fehler": fehler or None,
        },
    ))


def _umlagerziele(session: Session, pruefung: InventoryCheck, standorte: list[Location]) -> list[tuple[str, str]]:
    """Where a roll that was not found can be moved to: every other
    location, and when one storage is checked also the other storages of
    this location (E-279). Value "3" = location 3 (its default storage),
    "3:7" = location 3, storage 7."""
    ziele: list[tuple[str, str]] = []
    if pruefung.storage_id is not None:
        lager = session.execute(
            select(Storage)
            .where(Storage.location_id == pruefung.location_id, Storage.id != pruefung.storage_id)
            .order_by(func.lower(Storage.name))
        ).scalars().all()
        ziele += [(f"{pruefung.location_id}:{s.id}", f"{pruefung.location.name} · {s.name}") for s in lager]
    ziele += [(str(s.id), s.name) for s in standorte if s.id != pruefung.location_id]
    return ziele


@router.post(SEITE + "/starten")
def inventur_starten(
    location_id: int = Form(...), storage_id: str = Form(default=""), session: Session = Depends(get_session)
) -> RedirectResponse:
    """Start a check of one location, or of one of its storages (E-279) -
    only if none is running, so it is always clear what an opened roll
    counts for (E-275)."""
    if laufende(session) is not None:
        return redirect_with_error(SEITE, t("modul.inventur.fehler.laeuft_schon"))
    standort = session.get(Location, location_id)
    if standort is None:
        return redirect_with_error("/", t("fehler.standort_nicht_gefunden"))
    lager_id = None
    if storage_id.strip().isdigit() and standort.storage_enabled:
        lager = session.get(Storage, int(storage_id))
        if lager is not None and lager.location_id == location_id:
            lager_id = lager.id
    session.add(InventoryCheck(location_id=location_id, storage_id=lager_id))
    session.commit()
    return RedirectResponse(SEITE, status_code=303)


def _gezaehlt(session: Session, pruefung: InventoryCheck, item: Item) -> JSONResponse:
    """Count the roll and say how it stands - the answer to the roll page
    and to reading a tag on the inventory page."""
    zaehlen(session, pruefung, item.id)
    session.commit()
    stand = auswerten(session, pruefung)
    if item.status == Status.CONSUMED:
        status = "verbraucht"
    elif not gehoert_dazu(pruefung, item):
        status = "fremd"
    else:
        status = "gefunden"
    return JSONResponse({
        "status": status,
        "nummer": item.id,
        "sorte": f"{item.product.anzeigename}",
        "standort": pruefung.ort,
        "gebucht_in": ort_der_rolle(item),
        "gefunden": len(stand.gefunden),
        "gebucht": len(stand.gebucht),
    })


@router.post(SEITE + "/fund")
def inventur_fund(item_id: int = Form(...), session: Session = Depends(get_session)) -> JSONResponse:
    """Called by the roll page: count the roll and say how it stands."""
    pruefung = laufende(session)
    if pruefung is None:
        return JSONResponse({"status": "keine"})
    return _gezaehlt(session, pruefung, rolle_oder_404(session, item_id))


@router.post(SEITE + "/tag")
def inventur_tag(
    request: Request,
    tag_id: str = Form(default=""),
    adresse: str = Form(default=""),
    session: Session = Depends(get_session),
) -> JSONResponse:
    """Read on the inventory page (E-278): the tag's ID names the roll it
    is assigned to right now. Only with the NFC module on - without it the
    reading button is not there either. A tag of another installation
    (E-279) counts nothing; the check is shared with "Tag lesen" on the
    roll list (E-288), see app/modules/nfc/tags.py."""
    if not modul_aktiv(session, "nfc"):
        raise HTTPException(status_code=404)
    pruefung = laufende(session)
    if pruefung is None:
        return JSONResponse({"status": "keine"})
    gelesen = gelesenen_tag_aufloesen(session, tag_id, adresse, request.headers.get("host", ""))
    if gelesen.status == "andere_installation":
        return JSONResponse({"status": "andere_installation", "adresse": gelesen.fremde_adresse})
    if gelesen.zuweisung is None:
        return JSONResponse({"status": "unbekannt"})
    return _gezaehlt(session, pruefung, rolle_oder_404(session, gelesen.zuweisung.item_id))


@router.post(SEITE + "/vorhanden/{item_id}")
def inventur_vorhanden(item_id: int, session: Session = Depends(get_session)) -> RedirectResponse:
    """Confirmed by hand on the inventory page (A-73)."""
    pruefung = laufende(session)
    if pruefung is not None:
        zaehlen(session, pruefung, rolle_oder_404(session, item_id).id)
        session.commit()
    return RedirectResponse(SEITE + "#nicht-gefunden", status_code=303)


@router.post(SEITE + "/fund/{item_id}/entfernen", response_model=None)
def inventur_fund_entfernen(
    item_id: int, request: Request, session: Session = Depends(get_session)
) -> JSONResponse | RedirectResponse:
    """"Doch nicht gefunden": take a find back - from the roll page (by
    script, answered with JSON) or from the inventory page."""
    pruefung = laufende(session)
    if pruefung is not None:
        session.execute(
            delete(InventoryFind).where(InventoryFind.check_id == pruefung.id, InventoryFind.item_id == item_id)
        )
        session.commit()
    if _will_json(request):
        return JSONResponse({"status": "entfernt"})
    return RedirectResponse(SEITE, status_code=303)


@router.post(SEITE + "/rolle/{item_id}/verbraucht")
def inventur_rolle_verbraucht(item_id: int, session: Session = Depends(get_session)) -> RedirectResponse:
    """A roll that was not found is used up (A-74) - asks first, like
    everywhere (E-248)."""
    item = rolle_oder_404(session, item_id)
    if item.status != Status.CONSUMED:
        item.status = Status.CONSUMED
        item.consumed_at = datetime.utcnow()
        verlauf.eintragen(session, item, "verbraucht")
        session.commit()
    return RedirectResponse(SEITE + "#nicht-gefunden", status_code=303)


@router.post(SEITE + "/rolle/{item_id}/umlagern")
def inventur_rolle_umlagern(
    item_id: int, ziel: str = Form(...), session: Session = Depends(get_session)
) -> RedirectResponse:
    """Book a roll elsewhere: one that was not found here, or one found
    here but booked elsewhere ("Hierher umlagern"). `ziel` is "3" for
    location 3 - the roll takes its default storage, as when moving it on
    its page - or "3:7" for storage 7 of location 3 (E-279)."""
    item = rolle_oder_404(session, item_id)
    teile = ziel.split(":")
    if not all(teil.strip().isdigit() for teil in teile) or len(teile) > 2:
        return redirect_with_error(SEITE, t("fehler.standort_nicht_gefunden"))
    location_id = int(teile[0])
    if session.get(Location, location_id) is None:
        return redirect_with_error(SEITE, t("fehler.standort_nicht_gefunden"))
    if item.status == Status.CONSUMED:
        return redirect_with_error(SEITE, t("fehler.rolle_verbraucht"))
    lager = session.get(Storage, int(teile[1])) if len(teile) == 2 else None
    if lager is None or lager.location_id != location_id:
        # The default storage there, the one of its material first (E-291).
        lager = standard_lager(session, location_id, item.product)
    vorher = verlauf.ort_text(session, item.location_id, item.storage_id)
    item.location_id = location_id
    item.storage_id = lager.id if lager else None
    nachher = verlauf.ort_text(session, item.location_id, item.storage_id)
    if nachher != vorher:
        verlauf.eintragen(session, item, "umgelagert", alt=vorher, neu=nachher)
    session.commit()
    return RedirectResponse(SEITE, status_code=303)


@router.post(SEITE + "/abschliessen")
def inventur_abschliessen(session: Session = Depends(get_session)) -> RedirectResponse:
    """Finish the check: only the numbers stay of interest (E-275)."""
    pruefung = laufende(session)
    if pruefung is None:
        return RedirectResponse(SEITE, status_code=303)
    stand = auswerten(session, pruefung)
    pruefung.expected_count = len(stand.gebucht)
    pruefung.found_count = len(stand.gefunden)
    pruefung.finished_at = datetime.utcnow()
    session.commit()
    return RedirectResponse(f"/?location_id={pruefung.location_id}", status_code=303)


@router.post(SEITE + "/verwerfen")
def inventur_verwerfen(session: Session = Depends(get_session)) -> RedirectResponse:
    """Throw a running check away, with its finds - asks first (E-248)."""
    pruefung = laufende(session)
    if pruefung is not None:
        location_id = pruefung.location_id
        session.execute(delete(InventoryFind).where(InventoryFind.check_id == pruefung.id))
        session.delete(pruefung)
        session.commit()
        return RedirectResponse(f"/?location_id={location_id}", status_code=303)
    return RedirectResponse(SEITE, status_code=303)
