"""Pages of the NFC module (E-18, E-67 ff., E-174 ff.): writing a tag for a
roll and setting up the USB NFC reader on the PC.

Moved here from app/main.py with E-217. Whether the module is switched on
is not checked in these functions - the core blocks every address of a
module that is off (app/main.py, _modul_sperre). Every address defined
here must therefore match the patterns in modul.py; tests/test_module.py
checks that.

The roll page itself (app/templates/rolle.html) belongs to the core; it
shows the NFC block only while the module is on.
"""

from __future__ import annotations

import secrets
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from sqlalchemy.orm import Session

from app.core.sprache import t
from app.core.db import get_session
from app.core.hilfe import markdown_html
from app.core.rollen import rolle_oder_404
from app.core.templates import templates
from app.core.web import redirect_with_error
from app.models import Tag, TagAssignment
from app.models.item import Status
from app.modules.nfc.tags import aktive_tag_zuweisung, aktive_zuweisung_fuer_tag, gelesenen_tag_aufloesen

router = APIRouter()

# The finished .exe lies directly in the repository (not in the
# git-ignored nfc-pc-helfer/dist/, which is only PyInstaller's own build
# directory) - the server itself runs on Linux/Docker and could not build
# a Windows .exe at all (O-38/E-174/E-176, feedback from Peter,
# 2026-11-26: "Fertige .exe im Repo" [finished .exe in the repo]).
# This file: <project>/app/modules/nfc/router.py
NFC_HELFER_EXE_PFAD = Path(__file__).resolve().parents[3] / "nfc-pc-helfer" / "nfc-pc-helfer.exe"


@router.get("/einstellungen/nfc-pc-helfer", response_class=HTMLResponse)
def einstellungen_nfc_pc_helfer(request: Request) -> HTMLResponse:
    """USB NFC reader on the PC: explanation, status, download
    (O-38/E-174-E-177) - per device, hence under "Auf diesem Gerät" (on
    this device), not under the installation-wide settings."""
    return templates.TemplateResponse(
        request,
        "einstellungen_nfc_pc_helfer.html",
        {"exe_vorhanden": NFC_HELFER_EXE_PFAD.is_file()},
    )


@router.get("/einstellungen/nfc-pc-helfer/herunterladen")
def nfc_pc_helfer_herunterladen() -> FileResponse:
    if not NFC_HELFER_EXE_PFAD.is_file():
        raise HTTPException(status_code=404, detail=t("modul.nfc.fehler.nicht_bereitgestellt"))
    return FileResponse(
        NFC_HELFER_EXE_PFAD, filename="nfc-pc-helfer.exe", media_type="application/octet-stream"
    )


@router.get("/einstellungen/nfc-pc-helfer/anleitung", response_class=HTMLResponse)
def nfc_pc_helfer_anleitung(request: Request) -> HTMLResponse:
    """Reads nfc-pc-helfer/README.md directly from the running
    installation instead of pointing to the repository - an own
    installation may no longer have (continuous) internet access to it
    (feedback from Peter, 2026-11-26). The file is part of the Docker
    image anyway (see NFC_HELFER_EXE_PFAD above)."""
    pfad = NFC_HELFER_EXE_PFAD.parent / "README.md"
    if not pfad.is_file():
        raise HTTPException(status_code=404, detail=t("modul.nfc.fehler.anleitung_fehlt"))
    inhalt = markdown_html(pfad.read_text(encoding="utf-8"))
    return templates.TemplateResponse(
        request, "nfc_pc_helfer_anleitung.html", {"inhalt": inhalt}
    )


@router.get("/tags/finden")
def tag_finden(
    request: Request,
    tag_id: str = "",
    adresse: str = "",
    session: Session = Depends(get_session),
) -> dict:
    """"Tag lesen" on the roll list (E-288): which roll does the tag just
    read belong to? Answers with the path of its roll page, or with why
    there is none. A GET on purpose: it only looks up, changes nothing,
    and so stays open for an account that may only read (E-237)."""
    gelesen = gelesenen_tag_aufloesen(session, tag_id, adresse, request.headers.get("host", ""))
    if gelesen.status == "andere_installation":
        return {"status": "andere_installation", "adresse": gelesen.fremde_adresse}
    if gelesen.zuweisung is None:
        return {"status": "unbekannt", "tag_id": tag_id.strip()}
    rolle = rolle_oder_404(session, gelesen.zuweisung.item_id)
    return {
        "status": "rolle",
        "pfad": f"/rollen/{rolle.id}",
        # For "Tags umschreiben" (E-295): which roll a rewritten tag is on.
        "nummer": rolle.id,
        "sorte": f"{rolle.product.anzeigename}",
    }


@router.get("/tags/umschreiben", response_class=HTMLResponse)
def tags_umschreiben_seite(request: Request) -> HTMLResponse:
    """Rewrite tags after a move to another address (E-295): put the tags
    on one after another, each gets the address of this installation. The
    tag ID and its roll stay as they are - only what is written on the tag
    changes, so the server keeps nothing here; the page asks /tags/finden
    and writes by itself."""
    return templates.TemplateResponse(request, "tags_umschreiben.html", {})


@router.post("/rollen/{item_id}/tag-schreiben")
def tag_schreiben(
    item_id: int,
    vorhandene_id: str | None = Form(default=None),
    bestaetigt: bool = Form(default=False),
    session: Session = Depends(get_session),
) -> dict:
    """Creates a new tag if needed and returns the ID + path to the roll
    page, so the browser JS writes them to the tapped sticker via Web NFC
    (A-07/E-61).

    `vorhandene_id` is the ID the browser JS read from the tapped sticker
    beforehand (if we have written it before) - this shows whether it is
    still assigned to ANOTHER roll, before it is silently overwritten
    (feedback from Peter, 2026-11-14). If that other roll still counts
    towards the stock (not used up), nothing is saved without
    confirmation and the conflict is reported instead; if it is already
    used up, there is no real conflict any more and the tag is moved
    right away (feedback from Peter, 2026-11-25). Only with
    `bestaetigt=true` is the tag moved cleanly (old assignment ended, not
    simply a second one added)."""
    rolle = rolle_oder_404(session, item_id)
    if rolle.status == Status.CONSUMED:
        # A consumed roll gets no tag any more (E-259); the button on the
        # roll page is locked, this is the same rule on the server.
        raise HTTPException(status_code=409, detail=t("fehler.rolle_verbraucht"))
    zuweisung = aktive_tag_zuweisung(session, item_id)
    if zuweisung is not None:
        return {"tag_id": zuweisung.tag_id, "pfad": f"/rollen/{item_id}"}

    tag_id = vorhandene_id
    if vorhandene_id:
        vorhandener_tag = session.get(Tag, vorhandene_id)
        if vorhandener_tag is None:
            # An ID we never issued (e.g. a foreign/empty tag) - still
            # take over its own identity instead of inventing a new one.
            session.add(Tag(id=vorhandene_id))
            session.flush()
        else:
            fremde_zuweisung = aktive_zuweisung_fuer_tag(session, vorhandene_id)
            if fremde_zuweisung is not None and fremde_zuweisung.item_id != item_id:
                fremde_rolle = rolle_oder_404(session, fremde_zuweisung.item_id)
                if fremde_rolle.status != Status.CONSUMED and not bestaetigt:
                    # Only ask if the other roll still counts towards the
                    # stock - for a used up roll there is no real conflict
                    # any more (feedback from Peter, 2026-11-25).
                    return {
                        "konflikt": True,
                        "rolle_id": fremde_zuweisung.item_id,
                        "sortenname": fremde_rolle.product.anzeigename,
                    }
                fremde_zuweisung.unassigned_at = datetime.utcnow()
    else:
        tag = Tag(id=secrets.token_hex(4))
        session.add(tag)
        session.flush()
        tag_id = tag.id

    session.add(TagAssignment(tag_id=tag_id, item_id=item_id))
    session.commit()
    return {"tag_id": tag_id, "pfad": f"/rollen/{item_id}"}


@router.post("/rollen/{item_id}/tag-loesen")
def tag_loesen(
    item_id: int,
    request: Request,
    tag_id: str = Form(...),
    session: Session = Depends(get_session),
) -> Response:
    """Ends the assignment of a tag to this roll (E-293) - after a tag was
    put on the wrong roll, or when it is lost. Whether the tag itself was
    erased before is the page's business (it erases first and only then
    calls this, so a failed erase changes nothing here). `tag_id` is the
    tag the page showed: if the roll got another tag in the meantime
    (second window), nothing is changed. The tag itself stays known and
    can be written again for any roll.

    Two callers: the page script after erasing (asks for JSON) and the
    plain form "only remove assignment" (gets the roll page back)."""
    rolle_oder_404(session, item_id)
    skript = "application/json" in request.headers.get("accept", "")
    zuweisung = aktive_tag_zuweisung(session, item_id)
    if zuweisung is None or zuweisung.tag_id != tag_id.strip():
        if skript:
            return JSONResponse({"fehler": t("rolle.tag_loesen_veraltet")}, status_code=409)
        return redirect_with_error(f"/rollen/{item_id}", t("rolle.tag_loesen_veraltet"))
    zuweisung.unassigned_at = datetime.utcnow()
    session.commit()
    if skript:
        return JSONResponse({"ok": True})
    return RedirectResponse(f"/rollen/{item_id}", status_code=303)
