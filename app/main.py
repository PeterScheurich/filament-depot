"""FastAPI entry point (E-35)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    PlainTextResponse,
    RedirectResponse,
    Response,
)
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.color_names import COLOR_NAME_HINTS
from app.core import lager as lager_regeln
from app.core import migrationen, verlauf
from app.core.bestand import bestand_zeilen as _bestand_rows, ist_offen
from app.core.config import settings as installation
from app.core.versionswechsel import kopie_anlegen, versionswechsel_pruefen
from app.version import VERSION
from app.core.datensicherung import (
    NeuereSicherung,
    daten_exportieren,
    daten_importieren,
    daten_leeren,
    datenbank_ist_leer,
    sicherung_pruefen,
)
from app.core.db import Base, engine, get_session
from app.core.hilfe import kapitel_html, kapitel_liste
from app.core.module_flags import (
    eigene_schalter,
    gesperrtes_modul,
    modul_aktiv,
    modul_setzen,
    modul_status,
    schalter_uebernehmen,
)
from app.core.qr_code import erzeuge_qr_svg
from app.core.rollen import rolle_oder_404 as _get_item_or_404
from app.core.rollen import verbraucht_abgelehnt as _verbraucht_abgelehnt
from app.core.herkunft import FremdeHerkunft, kommt_von_fremder_seite
from app.core.sprache import SpracheMiddleware, t, tk, tn
from app.core.templates import templates
from app.core.auswahl import material_groups as _material_groups
from app.core.auswahl import nach_name
from app.core.auswahl import produkt_gruppen as _produkt_gruppen
from app.core.auswahl import vorhandene_materialnamen as _vorhandene_materialnamen
from app.core.verwendung import ist_verwendet
from app.core.web import DateiZuGross, anfrage_schema, datei_begrenzt_lesen, hole_oder_404
from app.core.web import ohne_browser_cache as _ohne_browser_cache
from app.core.web import redirect_with_error as _redirect_with_error
from app.core.web import zurueck_ziel as _zurueck_ziel
from app.core.web import weiter_zur_rollenerfassung as _weiter_zur_rollenerfassung
from app.models import (
    AppSettings,
    FilamentDetail,
    InventoryFind,
    Item,
    ItemEvent,
    Location,
    MailFund,
    Manufacturer,
    Material,
    Product,
    ProductGroup,
    ProductLink,
    SpoolType,
    StagingEntry,
    StagingStatus,
    StockSetting,
    Storage,
    StorageMaterialDefault,
    TagAssignment,
)
from app.models.item import LabelStatus, Status, SupplyType
from app.models.mailbox import Mailbox
from app.modules import MODUL_JE_KEY, MODULE, Modul
from app.modules.anmeldung.auth import admin_erforderlich, nur_lesen_sperre
from app.modules.anmeldung.middleware import AnmeldungMiddleware
from app.modules.anmeldung.router import router as anmeldung_router
from app.modules.katalog import source as katalog_source
from app.modules.katalog.router import router as katalog_router
from app.modules.katalog.vorschlaege import katalog_namensvorschlaege as _katalog_namensvorschlaege
from app.modules.katalog.vorschlaege import katalog_vorausfuellung as _katalog_vorausfuellung
from app.modules.katalog.vorschlaege import (
    katalog_vorschlaege_nachladen as _katalog_vorschlaege_nachladen,
)
from app.modules.etikettendruck.router import items_offenes_etikett
from app.modules.etikettendruck.router import router as etikettendruck_router
from app.modules.inventur.router import router as inventur_router
from app.farbschemata import router as farbschemata_router
from app.api import api_router, einstellungen_router as api_einstellungen_router
from app.modules.inventur.stand import laufende as _inventur_laufend
from app.modules.inventur.stand import letzte as _inventur_letzte
from app.modules.inventur.stand import zaehlen as _inventur_zaehlen
from app.modules.konnektoren.router import router as konnektoren_router
from app.modules.konnektoren.zuordnung import staging_vorausfuellung as _staging_vorausfuellung
from app.modules.mail_posteingang.router import router as mail_posteingang_router
from app.modules.nfc.router import router as nfc_router
from app.modules.nfc.tags import aktive_tag_zuweisung as _aktive_tag_zuweisung
from app.modules.nfc.tags import items_ohne_tag

# Fixed substitute value for "Mehrfarbig" (multicolor, E-186) instead of a
# real color code - used like any color_hex directly as a CSS background,
# so a valid CSS gradient is enough and no templates need to be changed.
MEHRFARBIG_FARBWERT = (
    "linear-gradient(90deg, #e40303, #ff8c00, #ffed00, #008026, #24408e, #732982)"
)

BASE_DIR = Path(__file__).resolve().parent
FILAMENT_GROUP_KEY = "filament"

class ModulAusgeschaltet(HTTPException):
    """The address belongs to a module that is switched off (E-214)."""

    def __init__(self, modul: Modul, meldung: str) -> None:
        super().__init__(status_code=403, detail=meldung)
        self.modul = modul


def _modul_sperre(request: Request, session: Session = Depends(get_session)) -> None:
    """Runs before every page: while a module is off, none of its addresses
    is served (E-103: "wenn, dann vollständig"). Enforced here once, from
    the address patterns each module declares - a single page cannot forget
    it, and the answer is the same everywhere."""
    modul = gesperrtes_modul(request.url.path, modul_status(session))
    if modul is not None:
        raise ModulAusgeschaltet(modul, t("fehler.modul_aus", name=t(modul.text("name"))))


def _herkunft_pruefen(request: Request) -> None:
    """Runs before every request, like the module check above: a form
    sent by a foreign web page is not carried out (E-234, details in
    app/core/herkunft.py)."""
    if kommt_von_fremder_seite(request):
        raise FremdeHerkunft(status_code=403, detail=t("fehler.fremde_herkunft"))


app = FastAPI(
    title="FilamentDepot",  # technical name (API schema), not shown on pages
    # Order: foreign page? - read-only account? - module switched off?
    dependencies=[Depends(_herkunft_pruefen), Depends(nur_lesen_sperre), Depends(_modul_sperre)],
)
app.add_middleware(AnmeldungMiddleware)
# Added last = outermost: the language is known before anything else runs.
app.add_middleware(SpracheMiddleware)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.include_router(katalog_router)
app.include_router(anmeldung_router)
app.include_router(etikettendruck_router)
app.include_router(konnektoren_router)
app.include_router(mail_posteingang_router)
app.include_router(nfc_router)
app.include_router(inventur_router)
app.include_router(farbschemata_router)
app.include_router(api_einstellungen_router)
app.include_router(api_router)


# --- Error pages (E-209) ----------------------------------------------
#
# Without these handlers every HTTPException ended as raw JSON
# ({"detail": "..."}) and every unexpected error as the bare text
# "Internal Server Error" - without navigation, e.g. on the phone after
# scanning the tag of a deleted roll. Pages opened by a person now get an
# error page in the normal layout. Requests made by scripts (fetch(), e.g.
# "Tag schreiben" or the NFC helper) keep the JSON answer they evaluate.

_FEHLER_TITEL = {
    403: tk("fehlerseite.titel_403"),
    404: tk("fehlerseite.titel_404"),
    405: tk("fehlerseite.titel_405"),
    422: tk("fehlerseite.titel_422"),
}
# Starlette's own English default texts ("Not Found", ...) are replaced;
# texts written in this app (e.g. "Rolle nicht gefunden") are shown as is.
_FEHLER_STANDARDTEXT = {
    403: tk("fehlerseite.text_403"),
    404: tk("fehlerseite.text_404"),
    405: tk("fehlerseite.text_405"),
}
_ENGLISCHE_STANDARDTEXTE = {"Not Found", "Forbidden", "Method Not Allowed"}


def _will_html(request: Request) -> bool:
    """Browsers ask for text/html when a person opens a page or sends a
    form; fetch() from our own scripts asks for */* and gets JSON."""
    return "text/html" in request.headers.get("accept", "")


def _fehlerseite(
    request: Request,
    status_code: int,
    meldung: str,
    erklaerung: str | None = None,
    *,
    titel: str | None = None,
    link: tuple[str, str] | None = None,
) -> Response:
    try:
        return templates.TemplateResponse(
            request,
            "fehler.html",
            {
                "titel": titel or t(_FEHLER_TITEL.get(status_code, tk("fehlerseite.titel_allgemein"))),
                "meldung": meldung,
                "erklaerung": erklaerung,
                "link": link,  # (text, address) of one more way on, optional
            },
            status_code=status_code,
        )
    except Exception:  # noqa: BLE001 - last resort, e.g. database unreachable
        return PlainTextResponse(meldung, status_code=status_code)


@app.exception_handler(StarletteHTTPException)
async def http_fehler_anzeigen(request: Request, exc: StarletteHTTPException) -> Response:
    if exc.status_code < 400 or not _will_html(request):
        return await http_exception_handler(request, exc)
    meldung = str(exc.detail) if exc.detail else ""
    if not meldung or meldung in _ENGLISCHE_STANDARDTEXTE:
        if exc.status_code in _FEHLER_STANDARDTEXT:
            meldung = t(_FEHLER_STANDARDTEXT[exc.status_code])
        else:
            meldung = t("fehlerseite.text_allgemein", status=exc.status_code)
    if isinstance(exc, FremdeHerkunft):
        return _fehlerseite(
            request,
            exc.status_code,
            meldung,
            t("fehler.fremde_herkunft_erklaerung"),
            titel=t("fehler.fremde_herkunft_titel"),
        )
    if isinstance(exc, ModulAusgeschaltet):
        return _fehlerseite(
            request,
            exc.status_code,
            meldung,
            t("fehler.modul_aus_erklaerung"),
            titel=t("fehler.modul_aus_titel"),
            link=(t("fehler.zu_den_modulen"), "/einstellungen/module"),
        )
    return _fehlerseite(request, exc.status_code, meldung)


@app.exception_handler(RequestValidationError)
async def eingabe_fehler_anzeigen(request: Request, exc: RequestValidationError) -> Response:
    if not _will_html(request):
        return await request_validation_exception_handler(request, exc)
    # Name the fields, so the message is of use ("location_id" is at least
    # recognisable); the forms themselves prevent this case in the browser.
    felder = sorted({str(fehler["loc"][-1]) for fehler in exc.errors() if fehler.get("loc")})
    if felder:
        meldung = t("fehlerseite.eingabe_felder", felder=", ".join(felder))
    else:
        meldung = t("fehlerseite.eingabe")
    return _fehlerseite(request, 422, meldung, t("fehlerseite.eingabe_erklaerung"))


@app.exception_handler(Exception)
async def unerwarteter_fehler_anzeigen(request: Request, exc: Exception) -> Response:
    """Anything not foreseen. The error itself still ends up in the server
    log (Starlette re-raises it after this answer has been sent)."""
    if not _will_html(request):
        return PlainTextResponse("Internal Server Error", status_code=500)
    return _fehlerseite(
        request,
        500,
        t("fehlerseite.unerwartet"),
        t("fehlerseite.unerwartet_erklaerung"),
    )


def _int_oder_none(wert: str) -> int | None:
    """Number from an address parameter; anything else counts as "not
    given" instead of ending in an error page (e.g. /?location_id=abc)."""
    try:
        return int(wert) if wert else None
    except ValueError:
        return None


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> FileResponse:
    """Classic path for tools that do not evaluate <link rel="icon"> (e.g. Dashy)."""
    return FileResponse(BASE_DIR / "static" / "icons" / "favicon.png")


def _name_fehler(
    session: Session, modell: type, spalte, name: str, eigene_id: int | None = None,
    *bedingungen, schon_da: str | None = None,
) -> str | None:
    """Check before creating or renaming master data: the name must not be
    empty and must not belong to another row. The columns are unique in
    the database; without this check a duplicate ended in an error 500
    (E-209). Creating used to ignore an empty name silently - now both
    say why nothing happened (O-92). `eigene_id` is the row being renamed
    (None when creating), `bedingungen` narrow where the name must be
    unique (a storage within its location), `schon_da` replaces the
    standard message for a duplicate."""
    if not name:
        return t("fehler.name_leer")
    abfrage = select(modell.id).where(spalte == name, *bedingungen)
    if eigene_id is not None:
        abfrage = abfrage.where(modell.id != eigene_id)
    if session.execute(abfrage).first() is not None:
        return schon_da or t("fehler.gibt_es_schon", name=name)
    return None


def _name_formular(
    request: Request, *, seitentitel: str, titel: str, liste: str, liste_text: str,
    aktion: str, name: str, fehler: str, hinweis: str | None = None,
) -> HTMLResponse:
    """The page for renaming master data that consists of a name only -
    location, manufacturer, storage (E-250). One template for all three;
    the route hands in the titles and addresses."""
    return templates.TemplateResponse(
        request,
        "name_form.html",
        {
            "seitentitel": seitentitel, "titel": titel, "liste": liste, "liste_text": liste_text,
            "aktion": aktion, "name": name, "fehler": fehler or None, "hinweis": hinweis,
        },
    )


_modul_aktiv = modul_aktiv  # app/core/module_flags.py – also used by the catalog module


@app.on_event("startup")
def on_startup() -> None:
    # A different version of the app than last time: copy the database
    # first; data of a newer version stop the start (E-269).
    versionswechsel_pruefen(installation.data_dir, installation.database_path, VERSION)
    # New tables come from create_all; changes to existing tables come
    # from the numbered steps, so any older database reaches the newest
    # structure in one go (E-307, app/core/migrationen.py).
    neu = migrationen.ist_leer(engine)
    Base.metadata.create_all(bind=engine)
    migrationen.schritte_ausfuehren(engine, neu)
    with Session(engine) as session:
        _ensure_filament_group(session)
        # The switches first: only an installation from before E-214 already
        # has the settings row whose old columns are carried over. Created
        # first, a new installation took them over too - and the old
        # catalog column says "on" (found with E-270).
        schalter_uebernehmen(session)
        _ensure_app_settings(session)
        session.commit()
        migrationen.nacharbeiten_ausfuehren(session)


def _ensure_app_settings(session: Session) -> AppSettings:
    """The single settings row (id=1) exists from the first start on.

    Before, it was only created when someone saved the module switches;
    code that simply read it (e.g. activating the login) crashed on a
    fresh installation (review 2026-11-27, E-206)."""
    zeile = session.get(AppSettings, 1)
    if zeile is None:
        zeile = AppSettings(id=1)
        session.add(zeile)
        session.flush()
    return zeile


def _ensure_filament_group(session: Session) -> ProductGroup:
    """Filament is the only product group of the first version (E-37)."""
    group = session.execute(
        select(ProductGroup).where(ProductGroup.key == FILAMENT_GROUP_KEY)
    ).scalar_one_or_none()
    if group is None:
        group = ProductGroup(key=FILAMENT_GROUP_KEY, name="Filament")
        session.add(group)
        session.flush()
    return group


def _filter_options(session: Session) -> dict:
    """Values for the filter bar (A-63): from all existing sorts/locations."""
    products = session.execute(select(Product)).scalars().all()
    locations = nach_name(session, Location)
    manufacturers = sorted({p.manufacturer.name for p in products}, key=str.casefold)
    colors = sorted({p.color_name for p in products}, key=str.casefold)
    materials = sorted(
        {p.filament_detail.material.name for p in products if p.filament_detail},
        key=str.casefold,
    )
    return {
        "manufacturers": manufacturers,
        "materials": materials,
        "colors": colors,
        "locations": locations,
    }


def _material_gruppieren(session: Session, items: list[Item]) -> list[dict]:
    """Stock per (base) material, with the colors present per material
    as badges (feedback from Peter, 2026-11-26) - "PLA Silk+" counts
    towards the subtotal of "PLA" (E-62), but stays visible as its own
    row when expanded."""
    anzahl: dict[int, int] = {}
    offen: dict[int, int] = {}  # opened rolls of it (E-308)
    # Keep the sort IDs seen for each material+color (feedback from
    # Peter, 2026-11-26: a click on a color should lead to the sort view
    # with the roll list) - unambiguous only if exactly one sort is
    # behind it, otherwise the template links to the filtered stock
    # overview instead.
    farben: dict[int, dict[str, dict]] = {}
    for item in items:
        detail = item.product.filament_detail
        if detail is None:
            continue  # product group other than filament (E-37) - does not occur at present
        material = detail.material
        anzahl[material.id] = anzahl.get(material.id, 0) + 1
        offen[material.id] = offen.get(material.id, 0) + ist_offen(item)
        eintrag = farben.setdefault(material.id, {})
        schluessel = item.product.color_hex or item.product.color_name
        farbe = eintrag.setdefault(
            schluessel,
            {
                "hex": item.product.color_hex,
                "name": item.product.color_name,
                "produkt_ids": set(),
                "anzahl": 0,
                "offen": 0,
            },
        )
        farbe["produkt_ids"].add(item.product_id)
        farbe["anzahl"] += 1
        farbe["offen"] += ist_offen(item)

    materialien = {m.id: m for m in session.execute(select(Material)).scalars().all()}
    gruppen: dict[int, dict] = {}
    for material_id, menge in anzahl.items():
        material = materialien.get(material_id)
        if material is None:
            continue
        basis = material.base_material or material
        gruppe = gruppen.setdefault(basis.id, {"basis": basis, "gesamt": 0, "offen": 0, "materialien": []})
        gruppe["gesamt"] += menge
        gruppe["offen"] += offen[material_id]
        farben_liste = []
        for farbe in farben[material_id].values():
            produkt_ids = farbe.pop("produkt_ids")
            farbe["produkt_id"] = next(iter(produkt_ids)) if len(produkt_ids) == 1 else None
            farben_liste.append(farbe)
        gruppe["materialien"].append(
            {
                "material": material,
                "anzahl": menge,
                "offen": offen[material_id],
                "farben": sorted(farben_liste, key=lambda f: f["name"].casefold()),
            }
        )
    ergebnis = sorted(gruppen.values(), key=lambda g: g["basis"].name.casefold())
    for gruppe in ergebnis:
        gruppe["materialien"].sort(key=lambda m: m["material"].name.casefold())
    return ergebnis


def _farben_gruppieren(items: list[Item]) -> list[dict]:
    """Stock per color code (feedback from Peter, 2026-11-26) - several
    color names on the same code (e.g. different manufacturers) are
    merged into one row."""
    gruppen: dict[str, dict] = {}
    for item in items:
        produkt = item.product
        schluessel = produkt.color_hex or f"name:{produkt.color_name.casefold()}"
        gruppe = gruppen.setdefault(schluessel, {"hex": produkt.color_hex, "namen": set(), "anzahl": 0, "offen": 0})
        gruppe["namen"].add(produkt.color_name)
        gruppe["anzahl"] += 1
        gruppe["offen"] += ist_offen(item)
    ergebnis = [
        {"hex": g["hex"], "name": " / ".join(sorted(g["namen"], key=str.casefold)), "anzahl": g["anzahl"], "offen": g["offen"]}
        for g in gruppen.values()
    ]
    ergebnis.sort(key=lambda g: g["name"].casefold())
    return ergebnis


@app.get("/bestand-zusammenfassung", response_class=HTMLResponse)
def bestand_zusammenfassung(
    request: Request,
    location_id: str = "",
    ansicht: str = "material",
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Total stock and stock grouped by (base) material or color, per
    location (feedback from Peter, 2026-11-26) - a page of its own, as
    the normal stock overview deliberately shows one row per sort (E-43)."""
    locations = nach_name(session, Location)
    location_id_int = _int_oder_none(location_id)
    if ansicht not in ("material", "farbe"):
        ansicht = "material"
    gesamt = 0
    gesamt_offen = 0
    gruppen = None
    farben = None
    if location_id_int:
        items = session.execute(
            select(Item).where(Item.status != Status.CONSUMED, Item.location_id == location_id_int)
        ).scalars().all()
        gesamt = len(items)
        gesamt_offen = sum(ist_offen(item) for item in items)
        if ansicht == "farbe":
            farben = _farben_gruppieren(items)
        else:
            gruppen = _material_gruppieren(session, items)
    return templates.TemplateResponse(
        request,
        "bestand_zusammenfassung.html",
        {
            "locations": locations,
            "location_id": location_id_int,
            "ansicht": ansicht,
            "gesamt": gesamt,
            "gesamt_offen": gesamt_offen,
            "gruppen": gruppen,
            "farben": farben,
        },
    )


@app.get("/", response_class=HTMLResponse)
def bestandsuebersicht(
    request: Request,
    manufacturer: str = "",
    material: str = "",
    color_name: str = "",
    location_id: str = "",
    fehler: str = "",
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Start page: the stock overview, filterable (E-40, E-43, A-63)."""
    # Empty values arrive as an empty string from the filter form (no
    # location selected), not as a missing parameter.
    location_id_int = _int_oder_none(location_id)
    rows = _bestand_rows(session)
    if manufacturer:
        rows = [r for r in rows if r["product"].manufacturer.name == manufacturer]
    if color_name:
        rows = [r for r in rows if r["product"].color_name == color_name]
    if material:
        rows = [
            r
            for r in rows
            if r["product"].filament_detail
            and r["product"].filament_detail.material.name == material
        ]
    if location_id_int:
        rows = [r for r in rows if r["location"].id == location_id_int]

    context = {
        "rows": rows,
        "filters": {
            "manufacturer": manufacturer,
            "material": material,
            "color_name": color_name,
            "location_id": location_id_int,
        },
        # Location is no longer an ordinary filter but the overarching
        # selection, which always has some value (Peter, 2026-11-14) –
        # so it does not count as "filter active".
        "filter_active": bool(manufacturer or material or color_name),
        "fehler": fehler or None,
        # As long as there is not a single roll yet, point to the first
        # steps instead of only showing "Kein Bestand" (no stock) (E-147).
        "erste_schritte_offen": not _gibt_es(session, Item),
    }
    # Inventory check of this location (module "Inventur", E-275): the
    # running one, if any, and the last result of the location shown.
    if _modul_aktiv(session, "inventur"):
        context["inventur_laufend"] = _inventur_laufend(session)
        context["inventur_letzte"] = _inventur_letzte(session, location_id_int) if location_id_int else None
        # A check may cover one storage only (E-279) - offered when the
        # location uses storages.
        standort = session.get(Location, location_id_int) if location_id_int else None
        context["inventur_lager"] = (
            nach_name(session, Storage, Storage.location_id == standort.id)
            if standort is not None and standort.storage_enabled
            else []
        )
    context.update(_filter_options(session))
    return templates.TemplateResponse(request, "bestand.html", context)


def _gibt_es(session: Session, modell: type) -> bool:
    return session.execute(select(modell.id).limit(1)).first() is not None


def _erste_schritte_erledigt(session: Session) -> dict[str, bool]:
    """Which required steps before the first roll are already done –
    derived from the data alone (E-147)."""
    return {
        "standort": _gibt_es(session, Location),
        "hersteller": _gibt_es(session, Manufacturer),
        "material": _gibt_es(session, Material),
        "sorte": _gibt_es(session, Product),
        "rolle": _gibt_es(session, Item),
    }


@app.get("/hilfe", response_class=HTMLResponse)
def hilfe(request: Request, session: Session = Depends(get_session)) -> HTMLResponse:
    """Help start page (E-147): first steps as a checklist that ticks
    itself off from the data, with the help chapters below."""
    erledigt = _erste_schritte_erledigt(session)
    antwort = templates.TemplateResponse(
        request,
        "hilfe.html",
        {
            "erledigt": erledigt,
            "anzahl_erledigt": sum(erledigt.values()),
            "kapitel": kapitel_liste(),
        },
    )
    # Otherwise the browser's back button shows an outdated state from the
    # cache – a step just completed still looked open (feedback from
    # Peter, 2026-11-17).
    return _ohne_browser_cache(antwort)


@app.get("/hilfe/stand")
def hilfe_stand(session: Session = Depends(get_session)) -> dict:
    """Progress of the first steps for the back bar on other pages
    (E-148). Must come before /hilfe/{name}, otherwise FastAPI would take
    "stand" for a chapter name."""
    erledigt = _erste_schritte_erledigt(session)
    return {"erledigt": sum(erledigt.values()), "gesamt": len(erledigt)}


@app.get("/hilfe/{name}", response_class=HTMLResponse)
def hilfe_kapitel(name: str, request: Request) -> HTMLResponse:
    gefunden = kapitel_html(name)
    if gefunden is None:
        raise HTTPException(status_code=404, detail=t("fehler.kapitel_nicht_gefunden"))
    titel, inhalt = gefunden
    return templates.TemplateResponse(
        request, "hilfe_kapitel.html", {"titel": titel, "inhalt": inhalt}
    )


@app.get("/einstellungen", response_class=HTMLResponse)
def einstellungen(
    request: Request, fehler: str = "", erfolg: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    """Overview of the settings as tiles, divided by whether a setting
    applies to all devices or only in this browser (E-149) – the earlier
    long single page had become confusing over time. The individual areas
    are on subpages of their own."""
    locations = session.execute(select(Location)).scalars().all()
    return templates.TemplateResponse(
        request,
        "einstellungen.html",
        {
            "fehler": fehler or None,
            "erfolg": erfolg or None,
            # For the display "Standard-Standort hier: …" (default location
            # here) – the location itself is kept per device in the browser,
            # only its name comes from here.
            # Passed as data; the template writes it into the script with
            # "tojson", which keeps a name like "</script>" from ending
            # the script block (O-74).
            "standort_namen": {str(location.id): location.name for location in locations},
            # For the tile "Module": every module with its state.
            "module_stand": [(MODUL_JE_KEY[key], aktiv) for key, aktiv in modul_status(session).items()],
        },
    )


@app.get("/einstellungen/stammdaten", response_class=HTMLResponse)
def einstellungen_stammdaten(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "einstellungen_stammdaten.html", {})


@app.get("/einstellungen/darstellung", response_class=HTMLResponse)
def einstellungen_darstellung(request: Request) -> HTMLResponse:
    """Appearance of this browser - acts at once, no save button (E-281)."""
    return templates.TemplateResponse(request, "einstellungen_darstellung.html", {})


@app.get("/einstellungen/vorbelegung", response_class=HTMLResponse)
def einstellungen_vorbelegung(request: Request, session: Session = Depends(get_session)) -> HTMLResponse:
    """Presets of this browser (default location) - saved with the button (E-281)."""
    locations = nach_name(session, Location)
    return templates.TemplateResponse(request, "einstellungen_vorbelegung.html", {"locations": locations})


@app.get("/einstellungen/geraet")
def einstellungen_geraet_alt() -> RedirectResponse:
    """The former page "Darstellung & Vorbelegung" (before E-281), for
    bookmarks: the appearance is what one looked for there most often."""
    return RedirectResponse("/einstellungen/darstellung", status_code=301)


@app.get("/einstellungen/module", response_class=HTMLResponse)
def einstellungen_module(
    request: Request, erfolg: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    """The one page on which every module is listed and switched (E-214)."""
    schalter = eigene_schalter(session)
    status = modul_status(session)
    zeilen = [
        {
            "modul": modul,
            "schalter": schalter[modul.key],
            "wirksam": status[modul.key],
            # Needed modules that are off: then the switch has no effect yet.
            "fehlt": [MODUL_JE_KEY[key] for key in modul.braucht if not status[key]],
            "braucht": [MODUL_JE_KEY[key] for key in modul.braucht],
        }
        for modul in MODULE
    ]
    return templates.TemplateResponse(
        request, "einstellungen_module.html", {"zeilen": zeilen, "erfolg": erfolg or None}
    )


@app.get("/einstellungen/datensicherung", response_class=HTMLResponse)
def einstellungen_datensicherung(
    request: Request,
    fehler: str = "",
    erfolg: str = "",
    tags: int = 0,
    postfaecher: int = 0,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "einstellungen_datensicherung.html",
        # After an import: tags assigned (E-295), mailboxes without
        # password (O-77).
        {
            "fehler": fehler or None,
            "erfolg": erfolg or None,
            "tags": tags if erfolg else 0,
            "postfaecher": postfaecher if erfolg else 0,
            # Empty: reading in (E-205). With data: restoring, which
            # replaces it after a question (E-309).
            "leer": datenbank_ist_leer(session),
        },
    )


@app.post("/einstellungen/module")
async def module_speichern(
    request: Request,
    session: Session = Depends(get_session),
    admin: object | None = Depends(admin_erforderlich),
) -> RedirectResponse:
    """Switch modules on/off (E-36, E-214) – applies to the whole
    installation, not per device. One form for all modules: each has a
    checkbox `modul_<key>`; the browser does not send an unchecked
    checkbox at all, so a missing field means the module is off. Modules
    with a setup page of their own (login) are not switched here.
    With login active, for admins only (E-117)."""
    formular = await request.form()
    for modul in MODULE:
        if modul.einrichtung is None:
            modul_setzen(session, modul.key, f"modul_{modul.key}" in formular)
    session.commit()
    return RedirectResponse("/einstellungen/module?erfolg=1", status_code=303)


@app.post("/einstellungen/module/{key}/einschalten")
def modul_einschalten(
    key: str,
    zurueck: str = Form(""),
    session: Session = Depends(get_session),
    admin: object | None = Depends(admin_erforderlich),
) -> RedirectResponse:
    """Switch on one module from the place where it is offered (E-270),
    then back to that place. The same switch as on the module page, so it
    is switched off there again. Not for modules with a setup page of
    their own (login)."""
    modul = MODUL_JE_KEY.get(key)
    if modul is None or modul.einrichtung is not None:
        raise HTTPException(status_code=404, detail=t("fehler.modul_nicht_gefunden"))
    modul_setzen(session, key, True)
    session.commit()
    return RedirectResponse(_zurueck_ziel(zurueck) or "/einstellungen/module?erfolg=1", status_code=303)


@app.get("/einstellungen/export")
def daten_export(
    session: Session = Depends(get_session),
    admin: object | None = Depends(admin_erforderlich),
) -> Response:
    """Complete data export as JSON – a schema-independent backup,
    important during the alpha phase (feedback from Peter, 2026-11-14).
    With login active, for admins only: the file holds the accounts
    (password hashes), API tokens and all settings (O-93, Peter
    2026-12-14). With login off it stays open, as everything else."""
    inhalt = json.dumps(daten_exportieren(session), indent=2, ensure_ascii=False)
    dateiname = f"filament-sicherung-{datetime.utcnow():%Y%m%d-%H%M}.json"
    return Response(
        content=inhalt,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{dateiname}"'},
    )


# Upper limit for a backup file. A backup of a large stock is a few
# megabytes; the limit only keeps a wrong or hostile file out of memory.
IMPORT_HOECHSTENS_MB = 50


@app.post("/einstellungen/import")
async def daten_import(
    datei: UploadFile = File(...),
    session: Session = Depends(get_session),
    admin: object | None = Depends(admin_erforderlich),
) -> RedirectResponse:
    """Fills an empty database from a previously exported JSON file.
    Deliberately only into an empty database, so that no existing data is
    mixed up or overwritten. With login active, for admins only (O-93) -
    an empty database has no login, so a fresh installation is open."""
    if not datenbank_ist_leer(session):
        return _redirect_with_error(
            "/einstellungen/datensicherung",
            t("datensicherung.import_nur_leer"),
        )
    inhalt = await _sicherung_lesen(datei)
    if isinstance(inhalt, RedirectResponse):
        return inhalt
    try:
        anzahl = daten_importieren(session, inhalt)
    except (TypeError, ValueError):
        session.rollback()
        return _redirect_with_error("/einstellungen/datensicherung", t("datensicherung.import_unlesbar"))
    return _nach_dem_einlesen(session, anzahl)


@app.post("/einstellungen/wiederherstellen")
async def daten_wiederherstellen(
    datei: UploadFile = File(...),
    session: Session = Depends(get_session),
    admin: object | None = Depends(admin_erforderlich),
) -> RedirectResponse:
    """Restore (E-309): replaces all data with that of a backup - for
    the case that is not an empty installation (Peter's installation
    test: the backup could not be brought back). The page asks first
    (data-rueckfrage). Before anything changes, the file is checked and
    the app makes a copy of the database as it is; emptying and reading
    in are one transaction, so a failure leaves everything as it was.
    For admins only, like the whole backup (O-93)."""
    inhalt = await _sicherung_lesen(datei)
    if isinstance(inhalt, RedirectResponse):
        return inhalt
    kopie = kopie_anlegen(Path(session.get_bind().url.database), "wiederherstellen")
    # The password of a mailbox is not in the file (O-77). A mailbox that
    # was here already - same server, same user - keeps it, instead of
    # having to be entered again after every restore.
    kennwoerter = {
        (postfach.imap_host, postfach.benutzername): postfach.kennwort
        for postfach in session.execute(select(Mailbox)).scalars()
        if postfach.kennwort
    }
    try:
        daten_leeren(session)
        anzahl = daten_importieren(session, inhalt)
    except (TypeError, ValueError):
        session.rollback()
        return _redirect_with_error("/einstellungen/datensicherung", t("datensicherung.import_unlesbar"))
    for postfach in session.execute(select(Mailbox).where(Mailbox.kennwort == "")).scalars():
        postfach.kennwort = kennwoerter.get((postfach.imap_host, postfach.benutzername), "")
    session.commit()
    return _nach_dem_einlesen(session, anzahl, kopie)


async def _sicherung_lesen(datei: UploadFile) -> dict | RedirectResponse:
    """The backup file of an import or restore, read and checked - or the
    way back to the page with the reason. Nothing is changed here."""
    try:
        rohdaten = await datei_begrenzt_lesen(datei, IMPORT_HOECHSTENS_MB)
    except DateiZuGross:
        return _redirect_with_error(
            "/einstellungen/datensicherung",
            t("fehler.datei_zu_gross", mb=IMPORT_HOECHSTENS_MB),
        )
    try:
        inhalt = json.loads(rohdaten.decode("utf-8"))
        sicherung_pruefen(inhalt)
    except NeuereSicherung as neuer:
        # O-77: a backup of a newer format is refused as a whole instead
        # of being read in halfway.
        return _redirect_with_error(
            "/einstellungen/datensicherung",
            t("datensicherung.import_neuer", version=neuer.version),
        )
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError, ValueError):
        return _redirect_with_error(
            "/einstellungen/datensicherung",
            t("datensicherung.import_unlesbar"),
        )
    return inhalt


def _nach_dem_einlesen(session: Session, anzahl: int, kopie: Path | None = None) -> RedirectResponse:
    """What follows reading a backup in, for import and restore alike."""
    # A backup can be older than the current schema: fill in missing
    # required fields here (app/core/migrationen.py), not only at program
    # start.
    migrationsmeldungen = migrationen.nacharbeiten_ausfuehren(session)
    meldung = tn("datensicherung.importiert", anzahl)
    if migrationsmeldungen:
        meldung += " " + t("datensicherung.nachtraeglich", liste="; ".join(migrationsmeldungen))
    if kopie is not None:
        # Where the data before the restore lies (E-309) - the way back.
        meldung += " " + t("datensicherung.kopie_vorher", datei=f"{kopie.parent.name}/{kopie.name}")
    # Tags came along (E-295): they still carry the address of the
    # installation they were written on - point to rewriting them.
    tags = session.execute(
        select(func.count()).select_from(TagAssignment).where(TagAssignment.unassigned_at.is_(None))
    ).scalar_one() if _modul_aktiv(session, "nfc") else 0

    # Mailboxes came without their password (O-77): it is not in the file.
    postfaecher = session.execute(
        select(func.count()).select_from(Mailbox).where(Mailbox.kennwort == "")
    ).scalar_one()

    from urllib.parse import quote

    return RedirectResponse(
        f"/einstellungen/datensicherung?erfolg={quote(meldung)}"
        + (f"&tags={tags}" if tags else "")
        + (f"&postfaecher={postfaecher}" if postfaecher else ""),
        status_code=303,
    )


@app.get("/standorte", response_class=HTMLResponse)
def standorte_liste(
    request: Request, fehler: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    locations = nach_name(session, Location)
    return templates.TemplateResponse(
        request, "standorte.html", {"locations": locations, "error": fehler or None}
    )


@app.post("/standorte")
def standort_anlegen(
    name: str = Form(...), session: Session = Depends(get_session)
) -> RedirectResponse:
    name = name.strip()
    fehler = _name_fehler(session, Location, Location.name, name)
    if fehler:
        return _redirect_with_error("/standorte", fehler)
    session.add(Location(name=name))
    session.commit()
    return RedirectResponse("/standorte", status_code=303)


@app.get("/standorte/{location_id}/bearbeiten", response_class=HTMLResponse)
def standort_bearbeiten_formular(
    location_id: int, request: Request, fehler: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    location = hole_oder_404(session, Location, location_id, t("fehler.standort_nicht_gefunden"))
    return _name_formular(
        request,
        seitentitel=t("name_form.standort_seitentitel"),
        titel=t("name_form.standort_bearbeiten"),
        liste="/standorte",
        liste_text=t("standorte.standorte"),
        aktion=f"/standorte/{location_id}/bearbeiten",
        name=location.name,
        fehler=fehler,
    )


@app.post("/standorte/{location_id}/bearbeiten")
def standort_bearbeiten(
    location_id: int, name: str = Form(""), session: Session = Depends(get_session)
) -> RedirectResponse:
    """Rename a location (E-250). Rolls, stock settings and storage refer
    to it by its id, so nothing else has to follow."""
    location = hole_oder_404(session, Location, location_id, t("fehler.standort_nicht_gefunden"))
    name = name.strip()
    fehler = _name_fehler(session, Location, Location.name, name, location_id)
    if fehler:
        return _redirect_with_error(f"/standorte/{location_id}/bearbeiten", fehler)
    location.name = name
    session.commit()
    return RedirectResponse("/standorte", status_code=303)


@app.post("/standorte/{location_id}/loeschen")
def standort_loeschen(
    location_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    location = session.get(Location, location_id)
    if location is None:
        return RedirectResponse("/standorte", status_code=303)
    if ist_verwendet(session, "standorte", location_id):
        return _redirect_with_error(
            "/standorte",
            t("fehler.standort_verwendet", name=location.name),
        )
    session.delete(location)
    session.commit()
    return RedirectResponse("/standorte", status_code=303)


@app.get("/lager", response_class=HTMLResponse)
def lager_liste(
    request: Request, fehler: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    """Storage master data per location (O-35/E-142/E-143)."""
    locations = nach_name(session, Location)
    storages = nach_name(session, Storage)
    storages_je_standort: dict[int, list[Storage]] = {}
    for storage in storages:
        storages_je_standort.setdefault(storage.location_id, []).append(storage)
    # Default storage per base material (E-291): only base materials, a
    # variant follows its base material.
    basis_materialien = nach_name(session, Material, Material.base_material_id.is_(None))
    return templates.TemplateResponse(
        request,
        "lager.html",
        {
            "locations": locations,
            "storages_je_standort": storages_je_standort,
            "basis_materialien": basis_materialien,
            "material_standards": lager_regeln.material_standards(session),
            "error": fehler or None,
        },
    )


@app.post("/lager/{location_id}/material-standards")
async def lager_material_standards_speichern(
    location_id: int, request: Request, session: Session = Depends(get_session)
) -> RedirectResponse:
    """Save the default storage per base material of one location (E-291).
    One field per base material, "material_<id>" = storage id, or empty
    for "the default storage of the location". A storage of another
    location or an unknown material is ignored."""
    if session.get(Location, location_id) is None:
        return _redirect_with_error("/lager", t("fehler.standort_nicht_gefunden"))
    formular = await request.form()
    lager_hier = set(session.execute(select(Storage.id).where(Storage.location_id == location_id)).scalars())
    basis_ids = set(session.execute(select(Material.id).where(Material.base_material_id.is_(None))).scalars())
    vorhanden = {
        eintrag.material_id: eintrag
        for eintrag in session.execute(
            select(StorageMaterialDefault).where(StorageMaterialDefault.location_id == location_id)
        ).scalars()
    }
    for material_id in basis_ids:
        wert = str(formular.get(f"material_{material_id}", "")).strip()
        storage_id = int(wert) if wert.isdigit() and int(wert) in lager_hier else None
        eintrag = vorhanden.get(material_id)
        if storage_id is None:
            if eintrag is not None:
                session.delete(eintrag)
        elif eintrag is None:
            session.add(StorageMaterialDefault(location_id=location_id, material_id=material_id, storage_id=storage_id))
        else:
            eintrag.storage_id = storage_id
    session.commit()
    return RedirectResponse(f"/lager#material-standards-{location_id}", status_code=303)


@app.post("/lager/{location_id}/funktion")
def lager_funktion_speichern(
    location_id: int,
    aktiv: bool = Form(default=False),
    session: Session = Depends(get_session),
    admin: object | None = Depends(admin_erforderlich),
) -> RedirectResponse:
    """Switch the storage function on/off per location – an admin
    decision (Peter, 2026-11-16), enforced on the server independently of
    hiding it in the interface, like the module switch (without active
    login still usable by everyone)."""
    location = session.get(Location, location_id)
    if location is not None:
        location.storage_enabled = aktiv
        session.commit()
    return RedirectResponse("/lager", status_code=303)


@app.post("/lager")
def lager_anlegen(
    location_id: int = Form(...),
    name: str = Form(...),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    """New storage at a location. The first storage of a location
    automatically becomes its default storage (E-142) – from the second
    on, it has to be set deliberately."""
    name = name.strip()
    fehler = _name_fehler(
        session, Storage, Storage.name, name, None, Storage.location_id == location_id,
        schon_da=t("fehler.lager_gibt_es_schon", name=name),
    )
    if fehler:
        return _redirect_with_error("/lager", fehler)
    hat_schon_lager = session.execute(
        select(Storage.id).where(Storage.location_id == location_id)
    ).first() is not None
    session.add(Storage(location_id=location_id, name=name, is_default=not hat_schon_lager))
    session.commit()
    return RedirectResponse("/lager", status_code=303)


@app.post("/lager/{storage_id}/standard")
def lager_standard_setzen(
    storage_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    """Sets which storage of a location is the default (E-142) – always
    exactly one per location, so reset all the others first."""
    storage = session.get(Storage, storage_id)
    if storage is not None:
        andere = session.execute(
            select(Storage).where(
                Storage.location_id == storage.location_id, Storage.id != storage_id
            )
        ).scalars().all()
        for andere_storage in andere:
            andere_storage.is_default = False
        storage.is_default = True
        session.commit()
    return RedirectResponse("/lager", status_code=303)


@app.get("/lager/{storage_id}/bearbeiten", response_class=HTMLResponse)
def lager_bearbeiten_formular(
    storage_id: int, request: Request, fehler: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    storage = hole_oder_404(session, Storage, storage_id, t("fehler.lager_nicht_gefunden"))
    return _name_formular(
        request,
        seitentitel=t("name_form.lager_seitentitel"),
        titel=t("name_form.lager_bearbeiten"),
        liste="/lager",
        liste_text=t("begriffe.lager"),
        aktion=f"/lager/{storage_id}/bearbeiten",
        name=storage.name,
        fehler=fehler,
        # two locations may each have a "Kiste 1": say which one this is
        hinweis=t("name_form.lager_am_standort", name=storage.location.name),
    )


@app.post("/lager/{storage_id}/bearbeiten")
def lager_bearbeiten(
    storage_id: int, name: str = Form(""), session: Session = Depends(get_session)
) -> RedirectResponse:
    """Rename a storage (E-250). Only the name: moving it to another
    location would move its rolls with it. The name is unique within its
    location, as when creating one."""
    storage = hole_oder_404(session, Storage, storage_id, t("fehler.lager_nicht_gefunden"))
    name = name.strip()
    fehler = _name_fehler(
        session, Storage, Storage.name, name, storage_id, Storage.location_id == storage.location_id,
        schon_da=t("fehler.lager_gibt_es_schon", name=name),
    )
    if fehler:
        return _redirect_with_error(f"/lager/{storage_id}/bearbeiten", fehler)
    storage.name = name
    session.commit()
    return RedirectResponse("/lager", status_code=303)


@app.post("/lager/{storage_id}/loeschen")
def lager_loeschen(
    storage_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    storage = session.get(Storage, storage_id)
    if storage is None:
        return RedirectResponse("/lager", status_code=303)
    if ist_verwendet(session, "lager", storage_id):
        return _redirect_with_error(
            "/lager", t("fehler.lager_verwendet", name=storage.name)
        )
    war_standard = storage.is_default
    location_id = storage.location_id
    # Its material defaults go with it (E-291): those materials fall back
    # to the default storage of the location.
    session.execute(delete(StorageMaterialDefault).where(StorageMaterialDefault.storage_id == storage_id))
    session.delete(storage)
    session.commit()
    if war_standard:
        # A remaining storage automatically takes over the default place,
        # instead of leaving the location without a default storage
        # (E-142/E-143: a storage is in effect always preset as long as
        # there is one).
        verbleibend = session.execute(
            select(Storage).where(Storage.location_id == location_id)
        ).scalars().first()
        if verbleibend is not None:
            verbleibend.is_default = True
            session.commit()
    return RedirectResponse("/lager", status_code=303)


def _bestandsfarben(session: Session) -> list[dict]:
    """One suggestion for the material identification color (E-187) per
    color code that is already attached to a sort - clips are probably
    printed in filament colors that exist anyway (feedback from Peter,
    2026-11-26). The "Mehrfarbig" placeholder (E-186) is not a real color
    code and is left out."""
    zeilen = session.execute(
        select(Product.color_hex, func.min(Product.color_name))
        .where(Product.color_hex.is_not(None), Product.color_hex != MEHRFARBIG_FARBWERT)
        .group_by(Product.color_hex)
        .order_by(func.min(Product.color_name))
    ).all()
    return [{"hex": hex_wert, "name": name} for hex_wert, name in zeilen]


DRUCKPARAMETER_FELDER = (
    "extruder_temp_min_c",
    "extruder_temp_max_c",
    "bed_temp_min_c",
    "bed_temp_max_c",
    "print_speed_min_mms",
    "print_speed_max_mms",
)


def _druckparameter_aus_formular(**rohwerte: str) -> dict[str, float | None]:
    return {feld: (float(wert) if wert else None) for feld, wert in rohwerte.items()}


class _Druckwerte:
    """The six print values of the sort form, read the same way when
    creating and when editing (O-92). An empty field means "not known"."""

    def __init__(
        self,
        extruder_temp_min_c: str = Form(""),
        extruder_temp_max_c: str = Form(""),
        bed_temp_min_c: str = Form(""),
        bed_temp_max_c: str = Form(""),
        print_speed_min_mms: str = Form(""),
        print_speed_max_mms: str = Form(""),
    ) -> None:
        self.werte = _druckparameter_aus_formular(
            extruder_temp_min_c=extruder_temp_min_c,
            extruder_temp_max_c=extruder_temp_max_c,
            bed_temp_min_c=bed_temp_min_c,
            bed_temp_max_c=bed_temp_max_c,
            print_speed_min_mms=print_speed_min_mms,
            print_speed_max_mms=print_speed_max_mms,
        )


def _sorte_form_daten(session: Session, **seite) -> dict:
    """What the sort form needs in every case - new, edit, duplicate
    hint (O-92: before that written out three times). `seite` adds what
    differs: heading, target, button text, pre-filled values."""
    return {
        "material_groups": _material_groups(session),
        "manufacturers": nach_name(session, Manufacturer),
        "spulentypen": nach_name(session, SpoolType),
        "color_hints": COLOR_NAME_HINTS,
        "mehrfarbig_wert": MEHRFARBIG_FARBWERT,
        **seite,
    }


def _druckparameter_quelle_bei_anlage(
    katalog_id: str | None, werte: dict[str, float | None], katalog_aktiv: bool
) -> dict[str, str]:
    """Mark only fields that really come from the catalog (temperatures
    – SpoolmanDB does not supply print speed) and whose adopted value has
    stayed unchanged (E-120).

    While the catalogue module is off the catalogue is not asked at all:
    looking the entry up could load the list from the internet, which a
    switched-off module must never do (E-218)."""
    if not katalog_id or not katalog_aktiv:
        return {}
    eintrag = katalog_source.eintrag_nach_id(katalog_id)
    if eintrag is None:
        return {}
    katalog_werte = {
        "extruder_temp_min_c": eintrag.extruder_temp_min,
        "extruder_temp_max_c": eintrag.extruder_temp_max,
        "bed_temp_min_c": eintrag.bed_temp_min,
        "bed_temp_max_c": eintrag.bed_temp_max,
    }
    return {
        feld: "catalog"
        for feld, katalog_wert in katalog_werte.items()
        if katalog_wert is not None and werte.get(feld) == katalog_wert
    }


def _druckparameter_quelle_nach_bearbeitung(
    alte_quelle: dict,
    alte_werte: dict[str, float | None],
    neue_werte: dict[str, float | None],
) -> dict[str, str]:
    """A field loses its "catalog" mark as soon as its value changes –
    unchanged fields keep their previous origin."""
    ergebnis = dict(alte_quelle)
    for feld in DRUCKPARAMETER_FELDER:
        if neue_werte.get(feld) != alte_werte.get(feld):
            ergebnis.pop(feld, None)
    return ergebnis


@app.get("/materialien", response_class=HTMLResponse)
def materialien_liste(
    request: Request,
    fehler: str = "",
    vorschlag: str = "",
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Material as master data of its own, grouped by base material (E-57/E-62).

    `vorschlag` pre-fills the name field (e.g. coming from the catalog,
    feedback from Peter 2026-11-15); `katalog_vorschlaege` lists catalog
    materials that do not exist as master data yet, for direct adoption –
    neither creates anything by itself (E-57/E-59)."""
    groups = _material_groups(session)
    bases = [group["base"] for group in groups]
    nachladen = _katalog_vorschlaege_nachladen(session)
    katalog_vorschlaege = [] if nachladen else _katalog_namensvorschlaege(
        session, katalog_source.material_liste, _vorhandene_materialnamen(session)
    )
    return _ohne_browser_cache(templates.TemplateResponse(
        request,
        "materialien.html",
        {
            "groups": groups,
            "bases": bases,
            "error": fehler or None,
            "vorschlag": vorschlag or None,
            "katalog_vorschlaege": katalog_vorschlaege,
            "katalog_vorschlaege_nachladen": nachladen,
        },
    ))


@app.post("/materialien")
def material_anlegen(
    name: str = Form(...),
    base_material_id: str = Form(""),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    """Creates a new material – as a base material, or directly as a
    variant of an existing base material (E-62). Without the second
    form a new variant first looked wrongly sorted, until it was linked
    afterwards via "Bearbeiten" (feedback 2026-11-13) – now it sits in
    the right place straight away."""
    name = name.strip()
    fehler = _name_fehler(session, Material, Material.name, name)
    if fehler:
        return _redirect_with_error("/materialien", fehler)
    session.add(
        Material(
            name=name,
            base_material_id=int(base_material_id) if base_material_id else None,
        )
    )
    session.commit()
    return RedirectResponse("/materialien", status_code=303)


@app.post("/materialien/{material_id}/loeschen")
def material_loeschen(
    material_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    material = session.get(Material, material_id)
    if material is None:
        return RedirectResponse("/materialien", status_code=303)
    if ist_verwendet(session, "materialien", material_id):
        # Two reasons, two messages: a variant is named, so it can be
        # found and moved first.
        variants = session.execute(
            select(Material.name).where(Material.base_material_id == material_id)
        ).scalars().all()
        if variants:
            return _redirect_with_error(
                "/materialien",
                t("fehler.material_hat_auspraegungen", name=material.name, liste=", ".join(variants)),
            )
        return _redirect_with_error(
            "/materialien",
            t("fehler.von_sorte_verwendet", name=material.name),
        )
    session.execute(delete(StorageMaterialDefault).where(StorageMaterialDefault.material_id == material_id))
    session.delete(material)
    session.commit()
    return RedirectResponse("/materialien", status_code=303)


@app.get("/materialien/{material_id}/bearbeiten", response_class=HTMLResponse)
def material_bearbeiten_formular(
    material_id: int, request: Request, fehler: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    material = hole_oder_404(session, Material, material_id, t("fehler.material_nicht_gefunden"))
    # Only base materials qualify as "Basiert auf" (based on) – no
    # multi-level nesting, and never the material itself.
    possible_bases = session.execute(
        select(Material)
        .where(Material.base_material_id.is_(None), Material.id != material_id)
        .order_by(func.lower(Material.name))
    ).scalars().all()
    return templates.TemplateResponse(
        request,
        "material_form.html",
        {
            "material": material,
            "possible_bases": possible_bases,
            "bestandsfarben": _bestandsfarben(session),
            "fehler": fehler or None,
        },
    )


@app.post("/materialien/{material_id}/bearbeiten")
def material_bearbeiten(
    material_id: int,
    name: str = Form(...),
    base_material_id: str = Form(""),
    description: str = Form(""),
    source_url: str = Form(""),
    color_hex: str = Form(""),
    color_hex_bestaetigt: str = Form(""),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    material = hole_oder_404(session, Material, material_id, t("fehler.material_nicht_gefunden"))
    name = name.strip()
    fehler = _name_fehler(session, Material, Material.name, name, material_id)
    if fehler:
        return _redirect_with_error(f"/materialien/{material_id}/bearbeiten", fehler)
    material.name = name
    material.base_material_id = int(base_material_id) if base_material_id else None
    material.description = description.strip() or None
    material.source_url = source_url.strip() or None
    if material.base_material_id is not None:
        # The identification color (E-187) applies to base materials only -
        # if this one becomes a variant, a color that may have been set is
        # dropped again.
        material.color_hex = None
    elif color_hex_bestaetigt and color_hex:
        material.color_hex = color_hex.strip()
    session.commit()
    return RedirectResponse("/materialien", status_code=303)


@app.get("/spulentypen", response_class=HTMLResponse)
def spulentypen_liste(
    request: Request,
    fehler: str = "",
    gewicht_vorschlag: str = "",
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Spool type as master data of its own (O-18): empty weight, shared by
    several sorts – independent of manufacturer or material.
    `gewicht_vorschlag` pre-fills the empty weight when, coming from the
    sort creation, the catalog names an empty weight but no matching
    spool type exists yet (E-120)."""
    spulentypen = nach_name(session, SpoolType)
    return _ohne_browser_cache(templates.TemplateResponse(
        request,
        "spulentypen.html",
        {
            "spulentypen": spulentypen,
            "fehler": fehler or None,
            "gewicht_vorschlag": gewicht_vorschlag or None,
        },
    ))


@app.post("/spulentypen")
def spulentyp_anlegen(
    label: str = Form(...),
    empty_weight_g: float = Form(...),
    katalog_gewicht_vorschlag: str = Form(""),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    label = label.strip()
    fehler = _name_fehler(session, SpoolType, SpoolType.label, label)
    if fehler:
        return _redirect_with_error("/spulentypen", fehler)
    # "catalog" only if the adopted weight still equals the catalog
    # suggestion with which the form was opened.
    quelle = (
        "catalog"
        if katalog_gewicht_vorschlag and empty_weight_g == float(katalog_gewicht_vorschlag)
        else None
    )
    session.add(SpoolType(label=label, empty_weight_g=empty_weight_g, empty_weight_source=quelle))
    session.commit()
    return RedirectResponse("/spulentypen", status_code=303)


@app.get("/spulentypen/{spool_type_id}/bearbeiten", response_class=HTMLResponse)
def spulentyp_bearbeiten_formular(
    spool_type_id: int, request: Request, fehler: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    spulentyp = hole_oder_404(session, SpoolType, spool_type_id, t("fehler.spulentyp_nicht_gefunden"))
    return templates.TemplateResponse(
        request, "spulentyp_form.html", {"spulentyp": spulentyp, "fehler": fehler or None}
    )


@app.post("/spulentypen/{spool_type_id}/bearbeiten")
def spulentyp_bearbeiten(
    spool_type_id: int,
    label: str = Form(...),
    empty_weight_g: float = Form(...),
    outer_diameter_mm: str = Form(""),
    height_mm: str = Form(""),
    hole_diameter_mm: str = Form(""),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    spulentyp = hole_oder_404(session, SpoolType, spool_type_id, t("fehler.spulentyp_nicht_gefunden"))
    label = label.strip()
    fehler = _name_fehler(session, SpoolType, SpoolType.label, label, spool_type_id)
    if fehler:
        return _redirect_with_error(f"/spulentypen/{spool_type_id}/bearbeiten", fehler)
    if empty_weight_g != spulentyp.empty_weight_g:
        # No longer the unchanged catalog value as soon as it is changed
        # by hand (E-120).
        spulentyp.empty_weight_source = None
    spulentyp.label = label
    spulentyp.empty_weight_g = empty_weight_g
    spulentyp.outer_diameter_mm = float(outer_diameter_mm) if outer_diameter_mm else None
    spulentyp.height_mm = float(height_mm) if height_mm else None
    spulentyp.hole_diameter_mm = float(hole_diameter_mm) if hole_diameter_mm else None
    session.commit()
    return RedirectResponse("/spulentypen", status_code=303)


@app.post("/spulentypen/{spool_type_id}/loeschen")
def spulentyp_loeschen(
    spool_type_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    spulentyp = session.get(SpoolType, spool_type_id)
    if spulentyp is None:
        return RedirectResponse("/spulentypen", status_code=303)
    if ist_verwendet(session, "spulentypen", spool_type_id):
        return _redirect_with_error(
            "/spulentypen",
            t("fehler.von_sorte_verwendet", name=spulentyp.label),
        )
    session.delete(spulentyp)
    session.commit()
    return RedirectResponse("/spulentypen", status_code=303)


@app.get("/hersteller", response_class=HTMLResponse)
def hersteller_liste(
    request: Request,
    fehler: str = "",
    vorschlag: str = "",
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Manufacturer as master data of its own (E-59). `vorschlag` pre-fills
    the name field, e.g. when, coming from the catalog, the manufacturer
    name there does not exist as master data yet (neighboring topic of
    O-17, feedback from Peter 2026-11-15) – creates nothing by itself,
    creating stays a deliberate click (E-57/E-59). `katalog_vorschlaege`
    lists catalog manufacturers that do not exist as master data yet, for
    direct adoption on this page itself."""
    manufacturers = nach_name(session, Manufacturer)
    nachladen = _katalog_vorschlaege_nachladen(session)
    katalog_vorschlaege = [] if nachladen else _katalog_namensvorschlaege(
        session, katalog_source.hersteller_liste, {m.name.lower() for m in manufacturers}
    )
    return _ohne_browser_cache(templates.TemplateResponse(
        request,
        "hersteller.html",
        {
            "manufacturers": manufacturers,
            "error": fehler or None,
            "vorschlag": vorschlag or None,
            "katalog_vorschlaege": katalog_vorschlaege,
            "katalog_vorschlaege_nachladen": nachladen,
        },
    ))


@app.post("/hersteller")
def hersteller_anlegen(
    name: str = Form(...), session: Session = Depends(get_session)
) -> RedirectResponse:
    name = name.strip()
    fehler = _name_fehler(session, Manufacturer, Manufacturer.name, name)
    if fehler:
        return _redirect_with_error("/hersteller", fehler)
    session.add(Manufacturer(name=name))
    session.commit()
    return RedirectResponse("/hersteller", status_code=303)


@app.get("/hersteller/{manufacturer_id}/bearbeiten", response_class=HTMLResponse)
def hersteller_bearbeiten_formular(
    manufacturer_id: int, request: Request, fehler: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    manufacturer = hole_oder_404(session, Manufacturer, manufacturer_id, t("fehler.hersteller_nicht_gefunden"))
    # The catalogue and the connectors find a manufacturer by its name -
    # worth saying before it is renamed, but only where one of them is on.
    erkennt_am_namen = _modul_aktiv(session, "katalog") or _modul_aktiv(session, "konnektoren")
    return _name_formular(
        request,
        seitentitel=t("name_form.hersteller_seitentitel"),
        titel=t("name_form.hersteller_bearbeiten"),
        liste="/hersteller",
        liste_text=t("hersteller.titel"),
        aktion=f"/hersteller/{manufacturer_id}/bearbeiten",
        name=manufacturer.name,
        fehler=fehler,
        hinweis=t("name_form.hersteller_hinweis") if erkennt_am_namen else None,
    )


@app.post("/hersteller/{manufacturer_id}/bearbeiten")
def hersteller_bearbeiten(
    manufacturer_id: int, name: str = Form(""), session: Session = Depends(get_session)
) -> RedirectResponse:
    """Rename a manufacturer (E-250). Its sorts refer to it by its id."""
    manufacturer = hole_oder_404(session, Manufacturer, manufacturer_id, t("fehler.hersteller_nicht_gefunden"))
    name = name.strip()
    fehler = _name_fehler(session, Manufacturer, Manufacturer.name, name, manufacturer_id)
    if fehler:
        return _redirect_with_error(f"/hersteller/{manufacturer_id}/bearbeiten", fehler)
    manufacturer.name = name
    session.commit()
    return RedirectResponse("/hersteller", status_code=303)


@app.post("/hersteller/{manufacturer_id}/loeschen")
def hersteller_loeschen(
    manufacturer_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    manufacturer = session.get(Manufacturer, manufacturer_id)
    if manufacturer is None:
        return RedirectResponse("/hersteller", status_code=303)
    if ist_verwendet(session, "hersteller", manufacturer_id):
        return _redirect_with_error(
            "/hersteller",
            t("fehler.von_sorte_verwendet", name=manufacturer.name),
        )
    session.delete(manufacturer)
    session.commit()
    return RedirectResponse("/hersteller", status_code=303)


@app.get("/sorten", response_class=HTMLResponse)
def sorten_liste(
    request: Request, fehler: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    """All sorts ever created, regardless of the current stock
    (feedback from Peter, 2026-11-14: there was no overview of all
    locally created filaments – so "Bambu Lab PLA, Schwarz"
    was created twice by accident). Stock is shown here only as
    additional information, not as the purpose of the page."""
    products = session.execute(
        select(Product)
        .join(Manufacturer)
        .order_by(func.lower(Manufacturer.name), func.lower(Product.name), func.lower(Product.color_name))
    ).scalars().all()

    bestand_je_sorte: dict[int, int] = {}
    offen_je_sorte: dict[int, int] = {}  # E-308
    for item in session.execute(
        select(Item).where(Item.status != Status.CONSUMED)
    ).scalars().all():
        bestand_je_sorte[item.product_id] = bestand_je_sorte.get(item.product_id, 0) + 1
        offen_je_sorte[item.product_id] = offen_je_sorte.get(item.product_id, 0) + ist_offen(item)

    return templates.TemplateResponse(
        request,
        "sorten.html",
        {"products": products, "bestand_je_sorte": bestand_je_sorte, "offen_je_sorte": offen_je_sorte, "fehler": fehler or None},
    )


@app.post("/sorten/{product_id}/loeschen")
def sorte_loeschen(
    product_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    """Deletable only as long as not a single roll (not even a used-up
    one – that would be history) is attached to this sort (feedback from
    Peter, 2026-11-14: sorts without stock should be deletable)."""
    product = session.get(Product, product_id)
    if product is None:
        return RedirectResponse("/sorten", status_code=303)
    if ist_verwendet(session, "sorten", product_id):
        return _redirect_with_error(
            "/sorten",
            t(
            "fehler.sorte_hat_rollen",
            name=product.anzeigename,
        ),
        )
    session.execute(delete(StockSetting).where(StockSetting.product_id == product_id))
    # Its links go with it (O-74, point 5): SQLite does not enforce the
    # foreign key here, and a new sort that gets the same id again would
    # otherwise show the old links. A connector row that was assigned to
    # this sort only forgets the assignment - the row itself stays.
    session.execute(delete(ProductLink).where(ProductLink.product_id == product_id))
    session.execute(
        update(StagingEntry).where(StagingEntry.assigned_product_id == product_id).values(assigned_product_id=None)
    )
    if product.filament_detail is not None:
        session.delete(product.filament_detail)
    session.delete(product)
    session.commit()
    return RedirectResponse("/sorten", status_code=303)


@app.get("/sorten/neu", response_class=HTMLResponse)
def sorte_neu_formular(
    request: Request,
    katalog_id: str | None = Query(default=None),
    staging_id: int | None = Query(default=None),
    weiter: str | None = Query(default=None),
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Create a sort by hand (A-03), pre-filled from the catalog
    (A-64, E-65) or from a connector staging row (O-28, feedback from
    Peter 2026-11-15: until then everything had to be typed in by hand
    for a sort that was still missing). In every case it is saved only
    when this form is submitted – neither catalog nor connector creates
    anything by itself."""
    vorausgefuellt = None
    katalog_fehler = None
    if katalog_id and not _modul_aktiv(session, "katalog"):
        katalog_fehler = t("sorte_form.katalog_aus")
    elif katalog_id:
        eintrag = katalog_source.eintrag_nach_id(katalog_id)
        if eintrag is None:
            katalog_fehler = t("sorte_form.katalogeintrag_fehlt")
        else:
            vorausgefuellt = _katalog_vorausfuellung(session, eintrag)
    elif staging_id and not _modul_aktiv(session, "konnektoren"):
        katalog_fehler = t("sorte_form.konnektoren_aus")
    elif staging_id:
        zeile = session.get(StagingEntry, staging_id)
        if zeile is None:
            katalog_fehler = t("sorte_form.position_fehlt")
        else:
            vorausgefuellt = _staging_vorausfuellung(session, zeile)

    return _ohne_browser_cache(templates.TemplateResponse(
        request,
        "sorte_form.html",
        _sorte_form_daten(
            session,
            product=None,
            detail=None,
            heading=t("aktion.neue_sorte"),
            action="/sorten/neu",
            submit_label=t("sorte_form.sorte_anlegen"),
            vorausgefuellt=vorausgefuellt,
            katalog_fehler=katalog_fehler,
            weiter=_weiter_zur_rollenerfassung(weiter),
        ),
    ))


def _farbcode_dubletten(
    session: Session, manufacturer_id: int, material_id: int, color_hex: str
) -> list[Product]:
    """When creating, checks for existing sorts with the same
    manufacturer, material and color code – only a hint, no blocking
    (E-57/E-59): the catalog (English) and the order mail (German) can
    create the same color under different names (feedback from Peter,
    2026-11-15). The color code is the only language-independent, exact
    anchor here – the name itself is deliberately ignored.
    Returns ALL matches, not only the first (feedback from Peter,
    2026-11-25): if a first duplicate was already confirmed and created,
    a further sort of the same color should warn not only against the
    oldest of them, but against each one."""
    if not color_hex:
        return []
    return list(
        session.execute(
            select(Product)
            .join(FilamentDetail)
            .where(
                Product.manufacturer_id == manufacturer_id,
                FilamentDetail.material_id == material_id,
                func.lower(Product.color_hex) == color_hex.lower(),
            )
            .order_by(Product.id)
        ).scalars().all()
    )


@app.post("/sorten/neu", response_class=HTMLResponse)
def sorte_anlegen(
    request: Request,
    manufacturer_id: int = Form(...),
    name: str = Form(...),
    color_name: str = Form(...),
    color_hex: str = Form(""),
    material_id: int = Form(...),
    diameter_mm: float = Form(1.75),
    net_weight_g: int = Form(1000),
    spool_type_id: str = Form(""),
    druckwerte: _Druckwerte = Depends(),
    katalog_id: str | None = Form(default=None),
    description: str = Form(""),
    color_hex_bestaetigt: bool = Form(default=False),
    mehrfarbig: bool = Form(default=False),
    dublette_bestaetigt: bool = Form(default=False),
    weiter: str | None = Form(default=None),
    session: Session = Depends(get_session),
) -> HTMLResponse:
    weiter = _weiter_zur_rollenerfassung(weiter)
    # Only a color that was really chosen counts – otherwise this holds
    # only the technical placeholder of the color field (#808080), which
    # would wrongly detect two different, both still "unset" colors as a
    # duplicate (feedback from Peter, 2026-11-25, E-153).
    # "Mehrfarbig" (E-186) replaces the color choice with a fixed rainbow
    # value instead of a real color code.
    color_hex_wert = (
        MEHRFARBIG_FARBWERT if mehrfarbig
        else color_hex if color_hex_bestaetigt and color_hex else None
    )
    druckparameter = druckwerte.werte
    # The rainbow value is identical for every multicolor sort - a
    # duplicate hint would be meaningless here, as it would trigger for
    # every further multicolor sort of the same manufacturer/material.
    dubletten = (
        [] if mehrfarbig or dublette_bestaetigt
        else _farbcode_dubletten(session, manufacturer_id, material_id, color_hex_wert or "")
    )
    if dubletten:
        eingabe = {
            "manufacturer_id": manufacturer_id,
            "material_id": material_id,
            "name": name,
            "color_name": color_name,
            "color_hex": color_hex_wert,
            "diameter_mm": diameter_mm,
            "net_weight_g": net_weight_g,
            "spool_type_id": int(spool_type_id) if spool_type_id else None,
            "spool_weight": None,
            "quelle_bezeichnung": None,
            "katalog_id": katalog_id,
            **druckparameter,
        }
        return templates.TemplateResponse(
            request,
            "sorte_form.html",
            _sorte_form_daten(
                session,
                product=None,
                detail=None,
                heading=t("aktion.neue_sorte"),
                action="/sorten/neu",
                submit_label=t("sorte_form.trotzdem_anlegen"),
                vorausgefuellt=eingabe,
                katalog_fehler=None,
                dubletten=dubletten,
                weiter=weiter,
            ),
        )

    group = _ensure_filament_group(session)
    product = Product(
        product_group_id=group.id,
        manufacturer_id=manufacturer_id,
        name=name.strip(),
        color_name=color_name.strip(),
        color_hex=color_hex_wert,
        catalog_ref=katalog_id or None,
        description=description.strip() or None,
    )
    session.add(product)
    session.flush()
    session.add(
        FilamentDetail(
            product_id=product.id,
            material_id=material_id,
            diameter_mm=diameter_mm,
            net_weight_g=net_weight_g,
            spool_type_id=int(spool_type_id) if spool_type_id else None,
            **druckparameter,
            druckparameter_quelle=_druckparameter_quelle_bei_anlage(
                katalog_id, druckparameter, _modul_aktiv(session, "katalog")
            ),
        )
    )
    session.commit()
    if weiter:
        # Started from "Rolle erfassen" (E-292): back there, the new sort
        # already chosen.
        trenner = "&" if "?" in weiter else "?"
        return RedirectResponse(f"{weiter}{trenner}product_id={product.id}", status_code=303)
    return RedirectResponse(f"/sorten/{product.id}", status_code=303)


@app.get("/sorten/{product_id}/bearbeiten", response_class=HTMLResponse)
def sorte_bearbeiten_formular(
    product_id: int, request: Request, session: Session = Depends(get_session)
) -> HTMLResponse:
    """Correct afterwards, e.g. a color that was left wrong."""
    product = _get_product_or_404(session, product_id)
    return _ohne_browser_cache(templates.TemplateResponse(
        request,
        "sorte_form.html",
        _sorte_form_daten(
            session,
            product=product,
            detail=product.filament_detail,
            heading=t("sorte.sorte_bearbeiten"),
            action=f"/sorten/{product_id}/bearbeiten",
            submit_label=t("allgemein.speichern"),
        ),
    ))


@app.post("/sorten/{product_id}/bearbeiten")
def sorte_bearbeiten(
    product_id: int,
    manufacturer_id: int = Form(...),
    name: str = Form(...),
    color_name: str = Form(...),
    color_hex: str = Form(""),
    material_id: int = Form(...),
    diameter_mm: float = Form(1.75),
    net_weight_g: int = Form(1000),
    spool_type_id: str = Form(""),
    druckwerte: _Druckwerte = Depends(),
    katalog_id: str | None = Form(default=None),
    description: str = Form(""),
    color_hex_bestaetigt: bool = Form(default=False),
    mehrfarbig: bool = Form(default=False),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    product = _get_product_or_404(session, product_id)
    product.manufacturer_id = manufacturer_id
    product.name = name.strip()
    product.color_name = color_name.strip()
    # Adopt only a color that was really chosen, not the technical
    # placeholder of the color field (#808080) – otherwise an untouched
    # color field would silently replace a previously real color with the
    # placeholder (E-153). "Mehrfarbig" (E-186) overrides this with the
    # fixed rainbow value instead of a real color code.
    if mehrfarbig:
        product.color_hex = MEHRFARBIG_FARBWERT
    elif color_hex_bestaetigt and color_hex:
        product.color_hex = color_hex
    product.description = description.strip() or None
    if katalog_id:
        product.catalog_ref = katalog_id
    spool_type_wert = int(spool_type_id) if spool_type_id else None
    neue_druckparameter = druckwerte.werte
    if product.filament_detail is None:
        session.add(
            FilamentDetail(
                product_id=product.id,
                material_id=material_id,
                diameter_mm=diameter_mm,
                net_weight_g=net_weight_g,
                spool_type_id=spool_type_wert,
                **neue_druckparameter,
                druckparameter_quelle=_druckparameter_quelle_bei_anlage(
                    katalog_id, neue_druckparameter, _modul_aktiv(session, "katalog")
                ),
            )
        )
    else:
        alte_werte = {
            feld: getattr(product.filament_detail, feld) for feld in DRUCKPARAMETER_FELDER
        }
        product.filament_detail.material_id = material_id
        product.filament_detail.diameter_mm = diameter_mm
        product.filament_detail.net_weight_g = net_weight_g
        product.filament_detail.spool_type_id = spool_type_wert
        for feld, wert in neue_druckparameter.items():
            setattr(product.filament_detail, feld, wert)
        product.filament_detail.druckparameter_quelle = _druckparameter_quelle_nach_bearbeitung(
            product.filament_detail.druckparameter_quelle or {}, alte_werte, neue_druckparameter
        )
    session.commit()
    return RedirectResponse(f"/sorten/{product_id}", status_code=303)


@app.post("/sorten/{product_id}/links")
def sorte_link_anlegen(
    product_id: int,
    label: str = Form(""),
    url: str = Form(...),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    """A further link for a sort, e.g. at another supplier (O-32) – any
    number of them, instead of the earlier single field."""
    product = _get_product_or_404(session, product_id)
    url = url.strip()
    if url:
        session.add(ProductLink(product_id=product.id, label=label.strip(), url=url))
        session.commit()
    # Stays expanded (feedback from Peter, 2026-11-15: it collapsed
    # unexpectedly after creating, although it had only just been opened).
    return RedirectResponse(f"/sorten/{product_id}?links_offen=1", status_code=303)


@app.post("/sorten/{product_id}/links/{link_id}/bearbeiten")
def sorte_link_bearbeiten(
    product_id: int,
    link_id: int,
    label: str = Form(""),
    url: str = Form(...),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    """Change a link afterwards, instead of having to delete it and create
    it anew (feedback from Peter, 2026-11-15)."""
    link = session.get(ProductLink, link_id)
    url = url.strip()
    if link is not None and link.product_id == product_id and url:
        link.label = label.strip()
        link.url = url
        session.commit()
    return RedirectResponse(f"/sorten/{product_id}?links_offen=1", status_code=303)


@app.post("/sorten/{product_id}/links/{link_id}/loeschen")
def sorte_link_loeschen(
    product_id: int, link_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    link = session.get(ProductLink, link_id)
    if link is not None and link.product_id == product_id:
        session.delete(link)
        session.commit()
    return RedirectResponse(f"/sorten/{product_id}?links_offen=1", status_code=303)


@app.get("/api/farbvorschlag")
def farbvorschlag(
    manufacturer_id: int, color_name: str, session: Session = Depends(get_session)
) -> dict:
    """Manufacturer-specific color memory (E-58): the hex value used last
    for manufacturer+color name, if recorded before."""
    product = session.execute(
        select(Product)
        .where(
            Product.manufacturer_id == manufacturer_id,
            Product.color_name == color_name,
            Product.color_hex.is_not(None),
        )
        .order_by(Product.id.desc())
    ).scalars().first()
    return {"color_hex": product.color_hex if product else None}


@app.get("/api/stammdaten-hersteller-material")
def stammdaten_hersteller_material(session: Session = Depends(get_session)) -> dict:
    """Current manufacturer/material/spool type list as JSON, so that the
    sort form can refresh it after a new entry via "Fehlt einer/eins?"
    (new tab) without reloading, without losing the other input."""
    daten = _sorte_form_daten(session)
    manufacturers, material_groups, spulentypen = (
        daten["manufacturers"], daten["material_groups"], daten["spulentypen"]
    )
    return {
        "manufacturers": [{"id": m.id, "name": m.name} for m in manufacturers],
        "material_groups": [
            {
                "base": {"id": group["base"].id, "name": group["base"].name},
                "variants": [{"id": v.id, "name": v.name} for v in group["variants"]],
            }
            for group in material_groups
        ],
        "spool_types": [
            {"id": s.id, "label": s.label, "empty_weight_g": s.empty_weight_g} for s in spulentypen
        ],
    }


@app.get("/api/produkte")
def produkte_liste(session: Session = Depends(get_session)) -> dict:
    """Current list of sorts as JSON, grouped by manufacturer (E-169), so
    that e.g. the connector can refresh it after a new entry via "Manuell
    anlegen (neuer Tab)" without reloading (feedback from Peter,
    2026-11-25: otherwise the dropdown did not know a sort that had just
    been created)."""
    return {"gruppen": _produkt_gruppen(session)}


@app.get("/wareneingang", response_class=HTMLResponse)
def wareneingang(request: Request, session: Session = Depends(get_session)) -> HTMLResponse:
    """One place for "the parcel has arrived" (E-239): leads to the ways
    of taking rolls into stock that exist already, and says what is still
    waiting. The page changes nothing itself.

    The numbers belong to modules; each is only counted while its module
    is on - the template shows the tiles under the same condition."""
    status = modul_status(session)
    offene_positionen = funde = ohne_tag = etikett_offen = 0
    if status["konnektoren"]:
        offene_positionen = session.execute(
            select(func.count()).select_from(StagingEntry).where(StagingEntry.status == StagingStatus.NEW)
        ).scalar_one()
    if status["mail_posteingang"]:
        funde = session.execute(select(func.count()).select_from(MailFund)).scalar_one()
    if status["nfc"]:
        ohne_tag = len(items_ohne_tag(session))
    if status["etikettendruck"]:
        etikett_offen = len(items_offenes_etikett(session))
    return _ohne_browser_cache(templates.TemplateResponse(
        request,
        "wareneingang.html",
        {
            "offene_positionen": offene_positionen,
            "funde": funde,
            "ohne_tag": ohne_tag,
            "etikett_offen": etikett_offen,
        },
    ))


@app.get("/rollen", response_class=HTMLResponse)
def rollen_liste(
    request: Request,
    material: str = "",
    verbraucht: bool = False,
    q: str = "",
    tag: str = "",
    lager: str = "",
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """All single rolls with their place - the answer to "where is the
    matching roll?" (E-238). The stock overview counts rolls per sort; this
    page shows each roll with location and storage.

    Two filters work on the server (material family, consumed rolls); the
    text search works in the page on the rows already loaded - the same
    pattern as the label queue (E-170)."""
    abfrage = select(Item)
    if not verbraucht:
        abfrage = abfrage.where(Item.status != Status.CONSUMED)
    items = list(session.execute(abfrage).scalars().all())

    def material_von(item: Item) -> Material | None:
        return item.product.filament_detail.material if item.product.filament_detail else None

    def basis_von(item: Item) -> Material | None:
        """The base material a roll belongs to: "PLA Silk+" counts as
        "PLA". Choosing a material therefore also shows its variants -
        the first place to look for an alternative."""
        eigenes = material_von(item)
        if eigenes is None:
            return None
        return eigenes.base_material or eigenes

    # Offered are the base materials that occur at all in the list.
    vorhandene = {basis.id: basis for basis in (basis_von(item) for item in items) if basis is not None}
    # The chosen material: a variant ("PLA Silk+") stands for its base
    # material, an unknown or broken value for "all". A material without
    # any roll stays in the selection, so the field shows what was chosen.
    gewaehlt = None
    gewaehltes_material = session.get(Material, int(material)) if material.isdigit() else None
    if gewaehltes_material is not None:
        basis = gewaehltes_material.base_material or gewaehltes_material
        gewaehlt = basis.id
        vorhandene.setdefault(basis.id, basis)
    basis_materialien = sorted(vorhandene.values(), key=lambda eintrag: eintrag.name.casefold())
    if gewaehlt is not None:
        items = [item for item in items if (basis_von(item) is not None and basis_von(item).id == gewaehlt)]

    # Tag and storage (E-274): "rolls with a tag, but without a storage".
    # The tag filter only while the NFC module is on - otherwise there are
    # no tags to speak of. An unknown value counts as "all".
    nfc = _modul_aktiv(session, "nfc")
    mit_tag = set(
        session.execute(select(TagAssignment.item_id).where(TagAssignment.unassigned_at.is_(None))).scalars()
    ) if nfc else set()
    tag = tag if nfc and tag in ("mit", "ohne") else ""
    if tag:
        items = [item for item in items if (item.id in mit_tag) == (tag == "mit")]
    alle_lager = nach_name(session, Storage)
    lager_ids = {str(eintrag.id) for eintrag in alle_lager}
    lager = lager if lager == "ohne" or lager in lager_ids else ""
    if lager == "ohne":
        items = [item for item in items if item.storage_id is None]
    elif lager:
        items = [item for item in items if str(item.storage_id) == lager]
    # Names of storages repeat across locations ("Kiste 1"): then the
    # location stands next to it.
    mehrere_standorte = len({eintrag.location_id for eintrag in alle_lager}) > 1
    lager_auswahl = [
        (str(eintrag.id), f"{eintrag.name} ({eintrag.location.name})" if mehrere_standorte else eintrag.name)
        for eintrag in alle_lager
    ]

    items.sort(
        key=lambda item: (
            item.product.manufacturer.name.casefold(),
            item.product.name.casefold(),
            item.product.color_name.casefold(),
            item.id,
        )
    )
    # Where the roll page leads back to: this list with its filters.
    zurueck = "/rollen" + (f"?{request.url.query}" if request.url.query else "")
    return _ohne_browser_cache(templates.TemplateResponse(
        request,
        "rollen.html",
        {
            "items": items,
            "material_von": material_von,
            "basis_materialien": basis_materialien,
            "material_gewaehlt": gewaehlt,
            "verbraucht": verbraucht,
            "tag_filter": tag,
            "lager_filter": lager,
            "lager_auswahl": lager_auswahl,
            "mit_tag": mit_tag,
            # Only handed back into the search field; the page itself
            # narrows the rows by it (see rollen.html).
            "suchtext": q,
            "lager_irgendwo_aktiv": any(item.storage is not None for item in items)
            or any(
                location.storage_enabled
                for location in session.execute(select(Location)).scalars().all()
            ),
            "irgendeine_rolle": session.execute(select(Item.id).limit(1)).first() is not None,
            "zurueck": zurueck,
        },
    ))


@app.get("/rollen/neu", response_class=HTMLResponse)
def rolle_neu_formular(
    request: Request,
    product_id: int | None = None,
    location_id: int | None = None,
    storage_id: int | None = None,
    inventur: bool = False,
    hinweis: str | None = None,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Roll entry with a quantity field (E-45). Sort/location can be
    preset (e.g. "+" in the stock overview, A-65). The sort selection can
    be narrowed step by step (manufacturer/material/color) instead of a
    single long list only – important for mobile goods receipt with a
    growing number of sorts (Peter, 2026-11-14, O-29)."""
    products = session.execute(
        select(Product).join(Manufacturer).order_by(func.lower(Manufacturer.name), func.lower(Product.name))
    ).scalars().all()
    locations = nach_name(session, Location)
    storages = nach_name(session, Storage)
    lager_je_standort: dict[int, list[dict]] = {}
    for storage in storages:
        lager_je_standort.setdefault(storage.location_id, []).append(
            {"id": storage.id, "name": storage.name, "standard": storage.is_default}
        )
    lager_aktive_standort_ids = [l.id for l in locations if l.storage_enabled]

    produkte_daten = [
        {
            "id": p.id,
            "hersteller": p.manufacturer.name,
            "material": p.filament_detail.material.name if p.filament_detail else "",
            "farbe": p.color_name,
            "label": p.anzeigename,
        }
        for p in products
    ]

    vorbelegtes_sorten_label = next(
        (p["label"] for p in produkte_daten if p["id"] == product_id), None
    )
    vorbelegtes_produkt = next((p for p in products if p.id == product_id), None)

    return templates.TemplateResponse(
        request,
        "rolle_neu.html",
        {
            "products": products,
            "locations": locations,
            "selected_product_id": product_id,
            # Only one location: nothing to choose (Peter, 2026-12-01).
            "selected_location_id": location_id or (locations[0].id if len(locations) == 1 else None),
            "hinweis": hinweis,
            "vorbelegtes_sorten_label": vorbelegtes_sorten_label,
            "vorbelegtes_produkt": vorbelegtes_produkt,
            "hersteller_optionen": sorted({p["hersteller"] for p in produkte_daten}, key=str.casefold),
            "material_optionen": sorted(
                {p["material"] for p in produkte_daten if p["material"]}, key=str.casefold
            ),
            "farbe_optionen": sorted({p["farbe"] for p in produkte_daten}, key=str.casefold),
            # Data for the script of the page; the template writes it with
            # "tojson" (never "safe"): names come from the catalog or a
            # mail and must not be able to end the script block (O-74).
            "produkte_daten": produkte_daten,
            "lager_je_standort": lager_je_standort,
            "lager_aktive_standort_ids": lager_aktive_standort_ids,
            "selected_storage_id": storage_id,
            # Back here after creating a missing sort (E-292), with what
            # was given to this page (location, inventory) kept.
            "weiter_hierher": "/rollen/neu" + (f"?{request.url.query}" if request.url.query else ""),
            # Default storage per base material (E-291), applied in the page.
            "material_standards": lager_regeln.material_standards(session),
            "basis_je_sorte": {
                p.id: basis.id for p in products if (basis := lager_regeln.basismaterial(p)) is not None
            },
            # Opened from a running inventory check (E-279): the new rolls
            # count as found, and the way back leads there.
            "aus_inventur": inventur and _modul_aktiv(session, "inventur") and _inventur_laufend(session) is not None,
        },
    )


@app.post("/rollen/neu", response_class=HTMLResponse)
def rolle_anlegen(
    request: Request,
    product_id: int = Form(...),
    location_id: int = Form(...),
    storage_id: int | None = Form(default=None),
    supply_type: str = Form(...),
    quantity: int = Form(1),
    inventur: bool = Form(False),
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Creates `quantity` rolls of the same sort/location/supply type (A-01–A-09)."""
    quantity = max(1, quantity)
    # The storage must match the chosen location (O-35) – otherwise ignore
    # it, instead of assigning a roll the storage of a foreign location.
    if storage_id is not None:
        passendes_lager = session.execute(
            select(Storage.id).where(Storage.id == storage_id, Storage.location_id == location_id)
        ).first()
        if passendes_lager is None:
            storage_id = None
    new_items = []
    for _ in range(quantity):
        item = Item(
            product_id=product_id,
            location_id=location_id,
            storage_id=storage_id,
            status=Status.PACKED,
            supply_type=SupplyType(supply_type),
            label_status=LabelStatus.OPEN,
        )
        session.add(item)
        new_items.append(item)
    session.flush()  # ids for the history
    for item in new_items:
        verlauf.eintragen(session, item, "erfasst", neu=verlauf.ort_text(session, location_id, storage_id))
    session.commit()
    for item in new_items:
        session.refresh(item)
    # Recorded from a running inventory check (E-279): the rolls are in
    # hand, so they count as found right away.
    pruefung = _inventur_laufend(session) if inventur and _modul_aktiv(session, "inventur") else None
    if pruefung is not None:
        for item in new_items:
            _inventur_zaehlen(session, pruefung, item.id)
        session.commit()
    if len(new_items) == 1:
        # With only one roll, go straight to the roll view (write tag, E-82),
        # instead of needing an extra click via the result list (E-84).
        return RedirectResponse(f"/rollen/{new_items[0].id}", status_code=303)
    # Redirect instead of rendering the result straight from the POST:
    # reloading that page sent the form again and created the same rolls a
    # second time (review 2026-11-27, E-210).
    ids = ",".join(str(item.id) for item in new_items)
    return RedirectResponse(f"/rollen/erfasst?ids={ids}", status_code=303)


@app.get("/rollen/erfasst", response_class=HTMLResponse)
def rollen_erfasst(
    request: Request, ids: str = "", session: Session = Depends(get_session)
) -> Response:
    """Result list after recording several rolls at once (E-46): one line
    per roll, to be worked through one by one. Only shows rolls, creates
    nothing - safe to reload. Must stay above GET /rollen/{item_id}."""
    id_liste = [int(teil) for teil in ids.split(",") if teil.strip().isdigit()]
    items = (
        session.execute(select(Item).where(Item.id.in_(id_liste)).order_by(Item.id)).scalars().all()
        if id_liste
        else []
    )
    if not items:
        return RedirectResponse("/", status_code=303)
    return templates.TemplateResponse(request, "rolle_ergebnis.html", {"items": items})


@app.post("/bestand/einstellung")
def bestand_einstellung_speichern(
    product_id: int = Form(...),
    location_id: int = Form(...),
    minimum_stock: int = Form(0),
    reorder_quantity: int = Form(0),
    manufacturer: str = Form(""),
    material: str = Form(""),
    color_name: str = Form(""),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    """Minimum stock/reorder quantity per sort+location (A-40/A-41/A-61)."""
    setting = session.execute(
        select(StockSetting).where(
            StockSetting.product_id == product_id,
            StockSetting.location_id == location_id,
        )
    ).scalar_one_or_none()
    if setting is None:
        setting = StockSetting(product_id=product_id, location_id=location_id)
        session.add(setting)
    setting.minimum_stock = max(0, minimum_stock)
    setting.reorder_quantity = max(0, reorder_quantity)
    session.commit()
    # Back to the same view (location + filter), instead of briefly
    # showing it unfiltered until the location redirect (E-79) kicks in
    # again – visible flashing/jumping back, Peter 2026-11-14.
    from urllib.parse import quote

    ziel = f"/?location_id={location_id}"
    if manufacturer:
        ziel += f"&manufacturer={quote(manufacturer)}"
    if material:
        ziel += f"&material={quote(material)}"
    if color_name:
        ziel += f"&color_name={quote(color_name)}"
    return RedirectResponse(ziel, status_code=303)


def _get_product_or_404(session: Session, product_id: int) -> Product:
    product = hole_oder_404(session, Product, product_id, t("fehler.sorte_nicht_gefunden"))
    return product


@app.get("/sorten/{product_id}", response_class=HTMLResponse)
def sortenansicht(
    product_id: int,
    request: Request,
    location_id: int | None = None,
    links_offen: bool = False,
    link_bearbeiten: int | None = None,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Sort view with roll list, filterable by location – without
    presetting, deliberately always "all" as the start (Peter,
    2026-11-14: for rolls, showing them together can well make sense,
    unlike in the stock overview)."""
    product = _get_product_or_404(session, product_id)
    items_query = select(Item).where(Item.product_id == product_id)
    if location_id:
        items_query = items_query.where(Item.location_id == location_id)
    items = session.execute(items_query.order_by(Item.id)).scalars().all()
    locations = nach_name(session, Location)
    links = session.execute(
        select(ProductLink).where(ProductLink.product_id == product_id).order_by(ProductLink.id)
    ).scalars().all()
    # Whether a roll already has a tag is visible at a glance instead of
    # only when opening the single roll (feedback from Peter, 2026-11-15).
    tag_je_item: dict[int, str] = {}
    if items:
        zuweisungen = session.execute(
            select(TagAssignment).where(
                TagAssignment.item_id.in_([item.id for item in items]),
                TagAssignment.unassigned_at.is_(None),
            )
        ).scalars().all()
        tag_je_item = {zuweisung.item_id: zuweisung.tag_id for zuweisung in zuweisungen}
    # Show the storage column only if the function is used somewhere
    # (O-35) – otherwise needless empty space for installations without
    # storage.
    lager_irgendwo_aktiv = any(location.storage_enabled for location in locations)
    return _ohne_browser_cache(templates.TemplateResponse(
        request,
        "sorte.html",
        {
            "product": product,
            "detail": product.filament_detail,
            "lager_irgendwo_aktiv": lager_irgendwo_aktiv,
            "links": links,
            "links_offen": links_offen or link_bearbeiten is not None,
            "link_bearbeiten": link_bearbeiten,
            "items": items,
            "tag_je_item": tag_je_item,
            "locations": locations,
            "selected_location_id": location_id,
        },
    ))


@app.get("/rollen/{item_id}", response_class=HTMLResponse)
def rollenansicht(
    item_id: int,
    request: Request,
    fehler: str = "",
    zurueck: str | None = None,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Roll view: status, remaining amount, location, label, tag (A-71)."""
    item = _get_item_or_404(session, item_id)
    locations = nach_name(session, Location)
    storages = session.execute(
        select(Storage)
        .where(Storage.location_id == item.location_id)
        .order_by(func.lower(Storage.name))
    ).scalars().all()
    zuweisung = _aktive_tag_zuweisung(session, item_id)
    rollen_url = str(request.url.replace(scheme=anfrage_schema(request), query=""))
    # A running inventory check (module "Inventur", E-275): the page counts
    # the roll by script, see rolle.html.
    inventur = _inventur_laufend(session) if _modul_aktiv(session, "inventur") else None
    return _ohne_browser_cache(templates.TemplateResponse(
        request,
        "rolle.html",
        {
            "item": item,
            "locations": locations,
            "storages": storages,
            # Suggested storage for a roll without one (E-291).
            "standard_lager": lager_regeln.standard_lager(session, item.location_id, item.product),
            "tag_zuweisung": zuweisung,
            "rollen_url": rollen_url,
            "qr_svg": erzeuge_qr_svg(rollen_url),
            "fehler": fehler or None,
            "zurueck_ziel": _zurueck_ziel(zurueck),
            "inventur": inventur,
            "verlauf": verlauf.verlauf(session, item),
        },
    ))


@app.post("/rollen/{item_id}/auspacken")
def rolle_auspacken(
    item_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    """Packed → in use; label "offen" (pending) again (A-13/A-23)."""
    item = _get_item_or_404(session, item_id)
    if item.status == Status.PACKED:
        item.status = Status.IN_USE
        item.in_use_since = datetime.utcnow()
        item.label_status = LabelStatus.OPEN
        verlauf.eintragen(session, item, "ausgepackt")
        session.commit()
    return RedirectResponse(f"/rollen/{item_id}", status_code=303)


@app.post("/rollen/{item_id}/verpacken")
def rolle_verpacken(
    item_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    """In use -> packed again (E-249): the way back after "Auspacken" was
    used by mistake, or for a roll that is stored away unused. Only from
    "in use" - a consumed roll stays consumed. The label keeps its state:
    unpacking has set it to "open" (A-23), and what it was before is not
    known any more."""
    item = _get_item_or_404(session, item_id)
    if item.status == Status.IN_USE:
        item.status = Status.PACKED
        item.in_use_since = None
        verlauf.eintragen(session, item, "verpackt")
        session.commit()
    return RedirectResponse(f"/rollen/{item_id}", status_code=303)


@app.post("/rollen/{item_id}/verbraucht")
def rolle_verbraucht(
    item_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    """In use → used up (A-15); stock drops (A-62 no longer counts it)."""
    item = _get_item_or_404(session, item_id)
    if item.status != Status.CONSUMED:
        item.status = Status.CONSUMED
        item.consumed_at = datetime.utcnow()
        verlauf.eintragen(session, item, "verbraucht")
        session.commit()
    return RedirectResponse(f"/rollen/{item_id}", status_code=303)


@app.post("/rollen/{item_id}/restmenge")
def rolle_restmenge(
    item_id: int,
    remaining_amount: str = Form(""),
    remaining_unit: str = Form("g"),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    """Rough remaining amount by hand, grams or percent (A-16)."""
    item = _get_item_or_404(session, item_id)
    if abgelehnt := _verbraucht_abgelehnt(item):
        return abgelehnt
    vorher = verlauf.menge_text(item.remaining_amount, item.remaining_unit)
    item.remaining_amount = float(remaining_amount) if remaining_amount else None
    item.remaining_unit = remaining_unit if remaining_amount else None
    nachher = verlauf.menge_text(item.remaining_amount, item.remaining_unit)
    if nachher != vorher:
        verlauf.eintragen(session, item, "restmenge", alt=vorher, neu=nachher)
    session.commit()
    return RedirectResponse(f"/rollen/{item_id}", status_code=303)


@app.post("/rollen/{item_id}/umlagern")
def rolle_umlagern(
    item_id: int,
    location_id: int = Form(...),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    """Relocation between locations (A-32), noted in the history (E-285)."""
    item = _get_item_or_404(session, item_id)
    if abgelehnt := _verbraucht_abgelehnt(item):
        return abgelehnt
    if location_id == item.location_id:
        return RedirectResponse(f"/rollen/{item_id}", status_code=303)
    vorher = verlauf.ort_text(session, item.location_id, item.storage_id)
    item.location_id = location_id
    # A storage belongs to exactly one location (O-35) – the previous one
    # does not fit at the new location. If the new location has a default
    # storage, the roll takes it over right away (otherwise it stays
    # unassigned until a storage is chosen by hand) - the one of its
    # material first, if set (E-291).
    standard_lager = lager_regeln.standard_lager(session, location_id, item.product)
    item.storage_id = standard_lager.id if standard_lager else None
    verlauf.eintragen(session, item, "umgelagert", alt=vorher, neu=verlauf.ort_text(session, location_id, item.storage_id))
    session.commit()
    return RedirectResponse(f"/rollen/{item_id}", status_code=303)


@app.post("/rollen/{item_id}/lager")
def rolle_lager(
    item_id: int,
    storage_id: int = Form(...),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    """Move between storages within the same location (O-35)."""
    item = _get_item_or_404(session, item_id)
    if abgelehnt := _verbraucht_abgelehnt(item):
        return abgelehnt
    passendes_lager = session.execute(
        select(Storage.id).where(Storage.id == storage_id, Storage.location_id == item.location_id)
    ).first()
    if passendes_lager is not None and storage_id != item.storage_id:
        vorher = verlauf.lager_text(session, item.storage_id)
        item.storage_id = storage_id
        verlauf.eintragen(session, item, "lager", alt=vorher, neu=verlauf.lager_text(session, storage_id))
        session.commit()
    return RedirectResponse(f"/rollen/{item_id}", status_code=303)


@app.post("/rollen/{item_id}/lieferform")
def rolle_lieferform(
    item_id: int,
    supply_type: str = Form(...),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    """Spool/refill could so far only be set on entry, not corrected
    afterwards (feedback from Peter, 2026-11-15)."""
    item = _get_item_or_404(session, item_id)
    if abgelehnt := _verbraucht_abgelehnt(item):
        return abgelehnt
    neu = SupplyType(supply_type)
    if neu != item.supply_type:
        verlauf.eintragen(session, item, "lieferform", alt=item.supply_type.value, neu=neu.value)
        item.supply_type = neu
    session.commit()
    return RedirectResponse(f"/rollen/{item_id}", status_code=303)


@app.post("/rollen/{item_id}/loeschen")
def rolle_loeschen(
    item_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    """Deletable only as long as the roll is still "verpackt" (packed) –
    once it has been in use or is used up, it counts as history
    (A-10/E-19) and, as before, can only be closed via "verbraucht
    melden" (mark as used up) (O-30, feedback from Peter 2026-11-15)."""
    item = session.get(Item, item_id)
    if item is None:
        return RedirectResponse("/", status_code=303)
    if item.status != Status.PACKED:
        return _redirect_with_error(
            f"/rollen/{item_id}",
            t("fehler.rolle_nicht_verpackt"),
        )
    product_id = item.product_id
    session.execute(delete(TagAssignment).where(TagAssignment.item_id == item_id))
    # Its history and inventory finds go with it (a packed roll may
    # already have been found in a check).
    session.execute(delete(ItemEvent).where(ItemEvent.item_id == item_id))
    session.execute(delete(InventoryFind).where(InventoryFind.item_id == item_id))
    session.delete(item)
    session.commit()
    return RedirectResponse(f"/sorten/{product_id}", status_code=303)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
