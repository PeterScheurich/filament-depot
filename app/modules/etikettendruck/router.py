"""Pages of the label module (A-20 to A-24, E-24): the queue of open labels,
the export for the own label printer, and marking labels as printed.

Moved here from app/main.py with E-217. Whether the module is switched on
is not checked in these functions - the core blocks every address of a
module that is off (app/main.py, _modul_sperre).

One page is shared: /etiketten also lists the rolls that still need an NFC
tag. It is therefore declared by both modules (see their modul.py) and
stays reachable while either of them is on; inside, it only shows the part
of the module that is on.
"""

from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from openpyxl import Workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import verlauf
from app.core.db import get_session
from app.core.module_flags import modul_aktiv
from app.core.rollen import rolle_oder_404, verbraucht_abgelehnt
from app.core.templates import templates
from app.core.web import basis_adresse, ohne_browser_cache
from app.models import Item
from app.models.item import LabelStatus, Status
from app.modules.nfc.tags import items_ohne_tag

router = APIRouter()


def items_offenes_etikett(session: Session) -> set[int]:
    """IDs of the (not used up) rolls whose label is still pending."""
    return set(
        session.execute(
            select(Item.id).where(
                Item.status != Status.CONSUMED, Item.label_status == LabelStatus.OPEN
            )
        ).scalars().all()
    )


@router.get("/etiketten", response_class=HTMLResponse)
def etiketten_warteschlange(
    request: Request,
    ohne_tag: bool = False,
    ohne_etikett: bool = False,
    eingestellt: bool = False,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """What still has to be done after creating: rolls without an NFC tag
    and/or with a pending label (QR code), depending on which of the two
    modules is active (A-21/A-22 for the label; feedback from Peter,
    2026-11-25, added the tag). Two independent filters instead of one
    fixed combination, because experience shows both are not always done
    in the same go (e.g. create sorts on the PC, write tags later on the
    phone) - without an own selection (first visit) the page shows both
    kinds at once. A finished roll disappears by itself as soon as it no
    longer matches the chosen filters."""
    nfc_aktiv = modul_aktiv(session, "nfc")
    etikettendruck_aktiv = modul_aktiv(session, "etikettendruck")
    if not eingestellt:
        ohne_tag = True
        ohne_etikett = True

    tag_fehlt_ids = items_ohne_tag(session) if nfc_aktiv else set()
    etikett_offen_ids = items_offenes_etikett(session) if etikettendruck_aktiv else set()
    anzuzeigen_ids: set[int] = set()
    if ohne_tag and nfc_aktiv:
        anzuzeigen_ids |= tag_fehlt_ids
    if ohne_etikett and etikettendruck_aktiv:
        anzuzeigen_ids |= etikett_offen_ids

    items = session.execute(
        select(Item).where(Item.id.in_(anzuzeigen_ids)).order_by(Item.id)
    ).scalars().all()
    return ohne_browser_cache(templates.TemplateResponse(
        request,
        "etiketten.html",
        {
            "items": items,
            "tag_fehlt_ids": tag_fehlt_ids,
            "etikett_offen_ids": etikett_offen_ids,
            "nfc_aktiv": nfc_aktiv,
            "etikettendruck_aktiv": etikettendruck_aktiv,
            "ohne_tag": ohne_tag,
            "ohne_etikett": ohne_etikett,
        },
    ))


def _etiketten_rows(session: Session, item_ids: list[int], base_url: str) -> list[list[str]]:
    """Rows for the export: ID, QR code (link to the roll), manufacturer,
    type, color (standard columns per E-24)."""
    items = session.execute(select(Item).where(Item.id.in_(item_ids))).scalars().all()
    # The header row is part of the file format, not of the user interface:
    # a label template in the printing software binds to these column names,
    # so they deliberately do not follow the language of the page (E-232).
    rows = [["ID", "QR-Code", "Hersteller", "Typ", "Farbe"]]
    for item in items:
        rows.append(
            [
                str(item.id),
                f"{base_url}rollen/{item.id}",
                item.product.manufacturer.name,
                item.product.name,
                item.product.color_name,
            ]
        )
    return rows


@router.get("/etiketten/export.csv")
def etiketten_export_csv(
    request: Request,
    item_ids: list[int] = Query(default=[]),
    session: Session = Depends(get_session),
) -> Response:
    rows = _etiketten_rows(session, item_ids, basis_adresse(request))
    buffer = io.StringIO()
    csv.writer(buffer).writerows(rows)
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="etiketten.csv"'},
    )


@router.get("/etiketten/export.xlsx")
def etiketten_export_xlsx(
    request: Request,
    item_ids: list[int] = Query(default=[]),
    session: Session = Depends(get_session),
) -> Response:
    rows = _etiketten_rows(session, item_ids, basis_adresse(request))
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Etiketten"
    for row in rows:
        sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return Response(
        content=buffer.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="etiketten.xlsx"'},
    )


@router.post("/etiketten/als-gedruckt")
def etiketten_als_gedruckt(
    item_ids: list[int] = Form(default=[]), session: Session = Depends(get_session)
) -> RedirectResponse:
    """Mark pending labels as done after printing (A-22)."""
    if item_ids:
        items = session.execute(select(Item).where(Item.id.in_(item_ids))).scalars().all()
        for item in items:
            if item.label_status != LabelStatus.PRINTED:
                verlauf.eintragen(session, item, "etikett_gedruckt")
            item.label_status = LabelStatus.PRINTED
        session.commit()
    return RedirectResponse("/etiketten", status_code=303)


@router.post("/rollen/{item_id}/etikett-offen")
def rolle_etikett_drucken(
    item_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    """Set a label to "offen" (pending) again - queue it for printing,
    whether it is new or one was lost (Peter, 2026-11-14). Redirects
    straight to the label queue, where the actual export/printing
    happens, instead of only changing the status."""
    item = rolle_oder_404(session, item_id)
    if abgelehnt := verbraucht_abgelehnt(item):
        return abgelehnt
    item.label_status = LabelStatus.OPEN
    session.commit()
    return RedirectResponse("/etiketten", status_code=303)
