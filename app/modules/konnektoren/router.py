"""Pages of the connectors module (O-28, E-119): the first connector
(Bambu Lab order mail) and the open positions. All of them lie under
"Wareneingang" (E-242); the page "Wareneingang" itself lists the
connectors, there is no overview of its own.

The open positions are ONE list for every connector (E-240): whatever
reads an order - an uploaded file, a mail found in a mailbox - writes into
the same staging table, and the page "Offene Positionen" is where its rows
are assigned to a sort and taken over as rolls. A connector page itself
only takes in data.

Moved here from app/main.py with E-216. Whether the module is switched on
is not checked in these functions - the core blocks every address of a
module that is off (app/main.py, _modul_sperre). Every address defined
here must therefore match the patterns in modul.py; tests/test_module.py
checks that.
"""

from __future__ import annotations

from datetime import datetime
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import verlauf
from app.core.sprache import t, tn
from app.core.auswahl import produkt_gruppen
from app.core.db import get_session
from app.core.templates import templates
from app.core.web import (
    DateiZuGross,
    datei_begrenzt_lesen,
    ohne_browser_cache,
    redirect_with_error,
    zurueck_ziel,
)
from app.core.lager import standard_lager
from app.models import Item, Location, Product, StagingEntry, StagingStatus
from app.models.item import LabelStatus, Status, SupplyType
from app.modules.katalog.abgleich import katalog_suchwort
from app.modules.konnektoren import bambu_bestellmail
from app.modules.konnektoren.basis import vorschlaege_speichern
from app.modules.konnektoren.verzeichnis import POSITIONEN_SEITE
from app.modules.konnektoren.zuordnung import sorte_vorschlag, staging_diagnose
from app.core.auswahl import nach_name

router = APIRouter()

BAMBU_SEITE = "/wareneingang/bambu-bestellmail"


def offene_positionen(session: Session) -> list[StagingEntry]:
    """Positions read from an order that are neither taken over nor
    discarded yet - of every connector, oldest first."""
    return list(
        session.execute(
            select(StagingEntry)
            .where(StagingEntry.status == StagingStatus.NEW)
            .order_by(StagingEntry.created_at, StagingEntry.id)
        ).scalars().all()
    )


def _mail_datum(wert: object) -> datetime | None:
    """The date of the mail as the connector stored it (ISO text), or None:
    positions read before E-240 have none, and a mail may lack the header."""
    if not isinstance(wert, str):
        return None
    try:
        return datetime.fromisoformat(wert)
    except ValueError:
        return None


def nach_bestellung(zeilen: list[StagingEntry]) -> list[dict]:
    """Groups positions by the order they come from, in the order given:
    a parcel is one order, and that is how its positions are looked for.
    Positions without an order number form a group of their own."""
    gruppen: dict[tuple[str, str], dict] = {}
    for zeile in zeilen:
        nummer = str(zeile.payload.get("order_number") or "")
        if nummer == "unbekannt":  # what the Bambu connector writes if it finds none
            nummer = ""
        gruppe = gruppen.setdefault(
            (zeile.connector, nummer),
            {"bestellnummer": nummer, "mail_datum": None, "eingelesen": zeile.created_at, "zeilen": []},
        )
        gruppe["zeilen"].append(zeile)
        if gruppe["mail_datum"] is None:
            gruppe["mail_datum"] = _mail_datum(zeile.payload.get("mail_date"))
    return list(gruppen.values())


@router.get(POSITIONEN_SEITE, response_class=HTMLResponse)
def positionen_liste(
    request: Request, fehler: str = "", erfolg: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    """Review step (O-28): assign each position to a sort and take it over
    as rolls, or discard it. Nothing is created before that."""
    zeilen = offene_positionen(session)
    locations = nach_name(session, Location)
    return ohne_browser_cache(templates.TemplateResponse(
        request,
        "positionen.html",
        {
            "gruppen": nach_bestellung(zeilen),
            "vorschlaege": {zeile.id: sorte_vorschlag(session, zeile.payload) for zeile in zeilen},
            "diagnosen": {zeile.id: staging_diagnose(session, zeile.payload) for zeile in zeilen},
            "katalog_suchworte": {
                zeile.id: katalog_suchwort(zeile.payload.get("material_hint", "")) for zeile in zeilen
            },
            "product_gruppen": produkt_gruppen(session),
            "locations": locations,
            "seite": POSITIONEN_SEITE,
            "fehler": fehler or None,
            "erfolg": erfolg or None,
        },
    ))


@router.post(POSITIONEN_SEITE + "/{staging_id}/uebernehmen", response_class=HTMLResponse)
def position_uebernehmen(
    request: Request,
    staging_id: int,
    product_id: int = Form(...),
    location_id: int = Form(...),
    supply_type: str = Form(...),
    zurueck: str | None = Form(default=None),
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Be able to write a tag right afterwards, without having to switch
    to the roll page first (feedback from Peter, 2026-11-15: makes goods
    receipt easier) - the same pattern as for "Rolle erfassen" (E-82/E-84):
    with exactly one roll straight to its page, otherwise the existing
    checklist to work through.

    `zurueck` passes on the calling page, so rolls created from there
    again have a way back to the remaining open items, instead of only to
    the stock overview (E-152).

    `supply_type` comes from a form field of its own, preset with the
    supply type recognized from the mail, but changeable by hand - an
    unrecognized supply type (e.g. Bambu's "Nachfüllpackung" instead of
    "Nachfüllung") used to block the takeover completely, although all
    other details were already there (feedback from Peter, 2026-11-25:
    "die vorhandenen Daten vorblenden und die Nutzenden entscheiden
    lassen" [pre-fill the existing data and let the users decide])."""
    ziel = zurueck_ziel(zurueck)
    zeile = session.get(StagingEntry, staging_id)
    if zeile is None or zeile.status != StagingStatus.NEW:
        return RedirectResponse(POSITIONEN_SEITE, status_code=303)
    menge = int(zeile.payload.get("quantity", 1))
    try:
        supply_type_wert = SupplyType(supply_type)
    except ValueError:
        return redirect_with_error(POSITIONEN_SEITE, t("modul.konnektoren.positionen.lieferform_fehlt"))
    # The default storage there, the one of the sort's material first
    # (E-291) - before, rolls from goods receipt got no storage at all.
    lager = standard_lager(session, location_id, session.get(Product, product_id))
    lager_id = lager.id if lager else None
    neue_rollen = []
    for _ in range(max(1, menge)):
        rolle = Item(
            product_id=product_id,
            location_id=location_id,
            storage_id=lager_id,
            status=Status.PACKED,
            supply_type=supply_type_wert,
            label_status=LabelStatus.OPEN,
        )
        session.add(rolle)
        neue_rollen.append(rolle)
    zeile.status = StagingStatus.DONE
    zeile.assigned_product_id = product_id
    session.flush()  # ids for the history
    for rolle in neue_rollen:
        verlauf.eintragen(session, rolle, "erfasst", neu=verlauf.ort_text(session, location_id, lager_id))
    session.commit()
    for rolle in neue_rollen:
        session.refresh(rolle)
    anhang = f"?zurueck={quote(ziel)}" if ziel else ""
    if len(neue_rollen) == 1:
        return RedirectResponse(f"/rollen/{neue_rollen[0].id}{anhang}", status_code=303)
    return templates.TemplateResponse(
        request, "rolle_ergebnis.html", {"items": neue_rollen, "zurueck_ziel": ziel}
    )


@router.post(POSITIONEN_SEITE + "/{staging_id}/verwerfen")
def position_verwerfen(staging_id: int, session: Session = Depends(get_session)) -> RedirectResponse:
    zeile = session.get(StagingEntry, staging_id)
    if zeile is not None and zeile.status == StagingStatus.NEW:
        zeile.status = StagingStatus.DISCARDED
        session.commit()
    return RedirectResponse(POSITIONEN_SEITE, status_code=303)


@router.get(BAMBU_SEITE, response_class=HTMLResponse)
def konnektor_bambu_bestellmail(
    request: Request, fehler: str = "", erfolg: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    """First connector of this kind (O-28): upload a shipping mail from
    Bambu Lab (.eml). What it recognizes goes to the open positions."""
    return ohne_browser_cache(templates.TemplateResponse(
        request,
        "konnektor_bambu.html",
        {
            "anzahl_offen": len(offene_positionen(session)),
            "seite": BAMBU_SEITE,
            "positionen_seite": POSITIONEN_SEITE,
            "fehler": fehler or None,
            "erfolg": erfolg or None,
        },
    ))


# Upper limit for an uploaded mail file: an order mail with its pictures
# is well below one megabyte.
MAIL_HOECHSTENS_MB = 10


@router.post(BAMBU_SEITE + "/hochladen")
async def konnektor_bambu_hochladen(
    datei: UploadFile = File(...), session: Session = Depends(get_session)
) -> RedirectResponse:
    try:
        rohdaten = await datei_begrenzt_lesen(datei, MAIL_HOECHSTENS_MB)
    except DateiZuGross:
        return redirect_with_error(BAMBU_SEITE, t("fehler.datei_zu_gross", mb=MAIL_HOECHSTENS_MB))
    try:
        vorschlaege = bambu_bestellmail.verarbeiten(rohdaten)
    except Exception:
        return redirect_with_error(BAMBU_SEITE, t("modul.konnektoren.bambu.unlesbar"))
    anzahl = vorschlaege_speichern(session, bambu_bestellmail.name, vorschlaege)
    if not anzahl:
        # Nothing new: stay here, where another file can be chosen.
        meldung = t("modul.konnektoren.bambu.nichts_erkannt")
        return RedirectResponse(f"{BAMBU_SEITE}?erfolg={quote(meldung)}", status_code=303)
    # Straight on to where the positions are worked through (E-240).
    meldung = tn("modul.konnektoren.bambu.erkannt", anzahl)
    return RedirectResponse(f"{POSITIONEN_SEITE}?erfolg={quote(meldung)}", status_code=303)
