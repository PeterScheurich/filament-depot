"""Own colour schemes (layout round, part E; E-282): create, edit and
delete them, and the preview while editing.

A scheme is data of the installation - saved with the button, like all
data (E-281). Choosing one is appearance and stays on the page
"Darstellung", per device. The colours themselves are worked out in
app/core/farbschema.py.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import farbschema
from app.core.db import get_session
from app.core.sprache import t, tk
from app.core.templates import templates
from app.models.color_scheme import ColorScheme

router = APIRouter()

LISTE = "/einstellungen/darstellung#eigene-schemata"

# The name of each measured pair and of each template, in the language of the page.
PAAR_TEXT = {
    "text": tk("farbschema.paar_text"),
    "nebentext": tk("farbschema.paar_nebentext"),
    "knopf_text": tk("farbschema.paar_knopf_text"),
    "link": tk("farbschema.paar_link"),
    "knopf_rahmen": tk("farbschema.paar_knopf_rahmen"),
    "feld_rahmen": tk("farbschema.paar_feld_rahmen"),
    "warnung": tk("farbschema.paar_warnung"),
    "erfolg": tk("farbschema.paar_erfolg"),
    "fehler": tk("farbschema.paar_fehler"),
}
VORLAGE_TEXT = {
    "hell": tk("farbschema.vorlage_hell"),
    "dunkel": tk("farbschema.vorlage_dunkel"),
    "hell-kontrast": tk("farbschema.vorlage_hell_kontrast"),
    "dunkel-kontrast": tk("farbschema.vorlage_dunkel_kontrast"),
}


def _messungen_mit_text(variablen: dict[str, str]) -> list[dict]:
    """The measurements with the name of each pair and the value written
    in the language of the page ("13,0:1")."""
    trenner = t("zahl.dezimaltrenner")

    def zahl(wert: float) -> str:
        return f"{wert:.1f}".rstrip("0").rstrip(".").replace(".", trenner) if wert % 1 else f"{int(wert)}"

    return [
        {
            **m,
            "text": t(PAAR_TEXT[m["name"]]),
            "wert_text": f"{m['wert']:.1f}".replace(".", trenner) + ":1",
            "minimum_text": zahl(m["minimum"]) + ":1",
        }
        for m in farbschema.messungen(variablen)
    ]


def _formular(
    request: Request, session: Session, *, schema: ColorScheme | None, name: str,
    bg: str, text: str, akzent: str, fehler: str | None = None, status_code: int = 200,
) -> HTMLResponse:
    variablen = farbschema.ableiten(bg, text, akzent)
    # Templates for a new scheme: the fixed ones and the own ones so far.
    vorlagen = [(key, t(VORLAGE_TEXT[key]), farben)
                for key, farben in farbschema.VORLAGEN.items()]
    if schema is None:
        for eigenes in session.execute(select(ColorScheme).order_by(func.lower(ColorScheme.name))).scalars():
            vorlagen.append((f"eigen-{eigenes.id}", eigenes.name, (eigenes.bg_hex, eigenes.text_hex, eigenes.accent_hex)))
    return templates.TemplateResponse(
        request,
        "farbschema_form.html",
        {
            "schema": schema,
            "name": name,
            "farben": {"bg": bg, "text": text, "akzent": akzent},
            "variablen": variablen,
            "dunkel": farbschema.ist_dunkel(bg),
            "messungen": _messungen_mit_text(variablen),
            "vorlagen": vorlagen,
            "fehler": fehler,
        },
        status_code=status_code,
    )


def _pruefen(session: Session, name: str, farben: list[str], eigene_id: int | None) -> tuple[str | None, list[str]]:
    """The error of a form, if any, and the colours as stored. Every error
    names what to change - no error page (Fertig-Liste, point 5)."""
    gueltige = [farbschema.gueltig(f) for f in farben]
    if not name:
        return t("fehler.name_leer"), farben
    if len(name) > 60:
        return t("farbschema.name_zu_lang"), farben
    doppelt = session.execute(
        select(ColorScheme.id).where(ColorScheme.name == name, ColorScheme.id != (eigene_id or 0))
    ).first()
    if doppelt is not None:
        return t("fehler.gibt_es_schon", name=name), farben
    if None in gueltige:
        return t("farbschema.farbcode_ungueltig"), farben
    gemessen = farbschema.kontrast(gueltige[1], gueltige[0])  # type: ignore[arg-type]
    if gemessen < farbschema.MIN_TEXT:
        wert = f"{gemessen:.1f}".replace(".", t("zahl.dezimaltrenner"))
        return t("farbschema.text_zu_schwach", wert=wert), gueltige  # type: ignore[return-value]
    return None, gueltige  # type: ignore[return-value]


@router.get("/einstellungen/farbschemata/neu", response_class=HTMLResponse)
def farbschema_neu(request: Request, vorlage: str = "hell", session: Session = Depends(get_session)) -> HTMLResponse:
    bg, text, akzent = farbschema.VORLAGEN.get(vorlage, farbschema.VORLAGEN["hell"])
    return _formular(request, session, schema=None, name="", bg=bg, text=text, akzent=akzent)


@router.post("/einstellungen/farbschemata")
def farbschema_anlegen(
    request: Request,
    name: str = Form(""),
    bg: str = Form(""),
    text: str = Form(""),
    akzent: str = Form(""),
    session: Session = Depends(get_session),
):
    name = name.strip()
    fehler, farben = _pruefen(session, name, [bg, text, akzent], None)
    if fehler:
        return _neu_zeigen(request, session, name, farben, fehler, schema=None)
    session.add(ColorScheme(name=name, bg_hex=farben[0], text_hex=farben[1], accent_hex=farben[2]))
    session.commit()
    return RedirectResponse(LISTE, status_code=303)


def _neu_zeigen(request, session, name, farben, fehler, schema):
    """The form again with what was typed, and the error above it. A colour
    that is not valid is replaced by the one of the light scheme, so the
    preview still shows something; the error names the field."""
    ersatz = farbschema.VORLAGEN["hell"]
    gemessen = [farbschema.gueltig(f) or ersatz[i] for i, f in enumerate(farben)]
    antwort = _formular(request, session, schema=schema, name=name, bg=gemessen[0], text=gemessen[1],
                        akzent=gemessen[2], fehler=fehler, status_code=400)
    return antwort


def _schema_oder_404(session: Session, schema_id: int) -> ColorScheme:
    schema = session.get(ColorScheme, schema_id)
    if schema is None:
        raise HTTPException(status_code=404, detail=t("farbschema.nicht_gefunden"))
    return schema


@router.get("/einstellungen/farbschemata/{schema_id}/bearbeiten", response_class=HTMLResponse)
def farbschema_bearbeiten_formular(
    schema_id: int, request: Request, session: Session = Depends(get_session)
) -> HTMLResponse:
    schema = _schema_oder_404(session, schema_id)
    return _formular(request, session, schema=schema, name=schema.name,
                     bg=schema.bg_hex, text=schema.text_hex, akzent=schema.accent_hex)


@router.post("/einstellungen/farbschemata/{schema_id}/bearbeiten")
def farbschema_bearbeiten(
    schema_id: int,
    request: Request,
    name: str = Form(""),
    bg: str = Form(""),
    text: str = Form(""),
    akzent: str = Form(""),
    session: Session = Depends(get_session),
):
    schema = _schema_oder_404(session, schema_id)
    name = name.strip()
    fehler, farben = _pruefen(session, name, [bg, text, akzent], schema_id)
    if fehler:
        return _neu_zeigen(request, session, name, farben, fehler, schema=schema)
    schema.name = name
    schema.bg_hex, schema.text_hex, schema.accent_hex = farben
    session.commit()
    return RedirectResponse(LISTE, status_code=303)


@router.post("/einstellungen/farbschemata/{schema_id}/loeschen")
def farbschema_loeschen(schema_id: int, session: Session = Depends(get_session)) -> RedirectResponse:
    """A device that has chosen this scheme falls back to "Automatisch" by
    itself: its data-theme then matches no rule any more."""
    schema = session.get(ColorScheme, schema_id)
    if schema is not None:
        session.delete(schema)
        session.commit()
    return RedirectResponse(LISTE, status_code=303)


@router.get("/einstellungen/farbschemata/vorschau")
def farbschema_vorschau(bg: str = "", text: str = "", akzent: str = "") -> JSONResponse:
    """The derived colours and the measurements while a scheme is edited -
    the same calculation as for saving and for the pages. Reads only."""
    farben = [farbschema.gueltig(f) for f in (bg, text, akzent)]
    if None in farben:
        return JSONResponse({"fehler": t("farbschema.farbcode_ungueltig")}, status_code=400)
    variablen = farbschema.ableiten(*farben)  # type: ignore[arg-type]
    return JSONResponse({
        "variablen": variablen,
        "dunkel": farbschema.ist_dunkel(farben[0]),  # type: ignore[arg-type]
        "messungen": _messungen_mit_text(variablen),
    })


def eigene_schemata(session: Session) -> list[dict]:
    """All own schemes for every page: name, the CSS rule, the base
    colours and the contrast of text on background (for the list)."""
    ergebnis = []
    trenner = t("zahl.dezimaltrenner")
    for schema in session.execute(select(ColorScheme).order_by(func.lower(ColorScheme.name))).scalars():
        regel = farbschema.css(schema.id, schema.bg_hex, schema.text_hex, schema.accent_hex)
        if not regel:
            continue
        wert = farbschema.kontrast(schema.text_hex, schema.bg_hex)
        ergebnis.append({
            "id": schema.id, "name": schema.name, "css": regel,
            "farben": (schema.bg_hex, schema.text_hex, schema.accent_hex),
            "kontrast_text": f"{wert:.1f}".replace(".", trenner) + ":1",
        })
    return ergebnis
