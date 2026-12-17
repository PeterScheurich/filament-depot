"""Routes of the catalogue module: filtering and showing SpoolmanDB entries
as a preview (E-65). Taking them over into the own sorts comes separately."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.sprache import t
from app.core.auswahl import material_groups, vorhandene_materialnamen
from app.core.db import get_session
from app.core.module_flags import modul_aktiv
from app.core.templates import templates
from app.core.web import weiter_zur_rollenerfassung
from app.models import Manufacturer, Material, Product
from app.modules.katalog import source
from app.modules.katalog.material_wiki_titles import MATERIAL_WIKIPEDIA_TITLES
from app.modules.katalog.abgleich import katalog_suchwort
from app.modules.katalog.abgleich import material_normalisiert as normalisiert
from app.modules.katalog.vorschlaege import katalog_namensvorschlaege

router = APIRouter()


@router.get("/katalog")
def katalog_ansicht(
    request: Request,
    hersteller: list[str] = Query(default=[]),
    material: list[str] = Query(default=[]),
    suche: str = "",
    weiter: str | None = Query(default=None),
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Secured on the server (in addition to hiding it in the
    navigation): calls no external address without the catalogue module
    switched on, not even through an old bookmark URL."""
    if not modul_aktiv(session, "katalog"):
        from urllib.parse import quote

        return RedirectResponse(
            f"/?fehler={quote(t("modul.katalog.fehler.aus"))}",
            status_code=303,
        )
    if source.muss_laden():
        # First a page that is visible at once with a loading notice, which
        # triggers the actual loading via /katalog/laden and then reloads
        # (feedback from Peter, 2026-11-17: on the first visit apparently
        # nothing happened for seconds).
        return templates.TemplateResponse(
            request,
            "katalog_laden.html",
            {"gueltig_minuten": source.CACHE_GUELTIGKEIT_SEKUNDEN // 60},
        )
    fehler: str | None = None
    hersteller_optionen: list[str] = []
    material_optionen: list[str] = []
    ergebnisse: list[source.KatalogEintrag] = []

    try:
        hersteller_optionen = source.hersteller_liste()
        material_optionen = source.material_liste()
        if hersteller or material:
            ergebnisse = source.gefiltert(hersteller, material)
    except source.KatalogNichtErreichbar:
        fehler = t("modul.katalog.fehler.nicht_abrufbar")

    # Recognize entries that were already taken over (catalog_ref, E-65),
    # so the preview shows duplicates instead of hiding them.
    vorhandene_produkte = {}
    if ergebnisse:
        katalog_ids = [eintrag.id for eintrag in ergebnisse]
        treffer = session.execute(
            select(Product).where(Product.catalog_ref.in_(katalog_ids))
        ).scalars().all()
        vorhandene_produkte = {p.catalog_ref: p for p in treffer}

    return templates.TemplateResponse(
        request,
        "katalog.html",
        {
            "fehler": fehler,
            "hersteller_optionen": hersteller_optionen,
            "material_optionen": material_optionen,
            "ausgewaehlte_hersteller": hersteller,
            "ausgewaehlte_material": material,
            "ergebnisse": ergebnisse,
            "gefiltert": bool(hersteller or material),
            "vorhandene_produkte": vorhandene_produkte,
            "anfangssuche": suche,
            # Came from "Rolle erfassen" (E-292): passed on to "take over",
            # so saving the sort leads back there.
            "weiter": weiter_zur_rollenerfassung(weiter),
        },
    )


@router.post("/katalog/laden")
def katalog_laden(session: Session = Depends(get_session)) -> Response:
    """Loads SpoolmanDB into the cache; 204 on success, 503 if not
    reachable. Also secured by the module switch - no external address
    without the catalogue module."""
    if not modul_aktiv(session, "katalog"):
        return Response(status_code=403)
    try:
        source.eintraege()
    except source.KatalogNichtErreichbar:
        return Response(status_code=503)
    return Response(status_code=204)


@router.get("/materialien/katalog-vorschlaege", response_class=HTMLResponse)
def materialien_katalog_vorschlaege(
    request: Request, session: Session = Depends(get_session)
) -> HTMLResponse:
    """Part of the materials page delivered afterwards (E-146): may wait
    for SpoolmanDB, the rest of the page is already there."""
    bases = [group["base"] for group in material_groups(session)]
    return templates.TemplateResponse(
        request,
        "_katalog_vorschlaege_material.html",
        {
            "bases": bases,
            "katalog_vorschlaege": katalog_namensvorschlaege(
                session, source.material_liste, vorhandene_materialnamen(session)
            ),
        },
    )


@router.get("/hersteller/katalog-vorschlaege", response_class=HTMLResponse)
def hersteller_katalog_vorschlaege(
    request: Request, session: Session = Depends(get_session)
) -> HTMLResponse:
    """Part of the manufacturers page delivered afterwards (E-146)."""
    vorhandene_namen = {
        name.lower() for name in session.execute(select(Manufacturer.name)).scalars()
    }
    return templates.TemplateResponse(
        request,
        "_katalog_vorschlaege_hersteller.html",
        {
            "katalog_vorschlaege": katalog_namensvorschlaege(
                session, source.hersteller_liste, vorhandene_namen
            ),
        },
    )


@router.get("/api/katalog-farben")
def katalog_farben(
    manufacturer_id: int,
    material_id: str = "",
    session: Session = Depends(get_session),
) -> dict:
    """Colors from the catalogue (SpoolmanDB) for a manufacturer,
    optionally narrowed down to a material - to click on when creating a
    sort by hand, instead of having to guess the color code (feedback
    from Peter, 2026-11-25: the color can hardly be recognized reliably
    from order mails, but from the catalogue it can). Empty if the
    catalogue module is off or SpoolmanDB is not reachable - only a help,
    not a mandatory step."""
    manufacturer = session.get(Manufacturer, manufacturer_id)
    if manufacturer is None:
        return {"farben": []}
    material = session.get(Material, int(material_id)) if material_id else None
    try:
        eintraege = source.gefiltert([manufacturer.name], None)
    except source.KatalogNichtErreichbar:
        return {"farben": []}

    if material is not None:
        basis = material.name.split(" ", 1)[0]
        zusatz = katalog_suchwort(material.name).lower()
        if zusatz == "basic":
            # SpoolmanDB mostly does not mark the "Basic" base line in the
            # name at all (unlike e.g. "Wood" or "Silk+") - without this
            # fallback the narrowing would wrongly find nothing.
            zusatz = ""
        material_normalisiert = normalisiert(material.name)

        def _material_passt(eintrag: source.KatalogEintrag) -> bool:
            # Product lines are inconsistent in SpoolmanDB: some only as a
            # name addition on a shared base material (e.g. "PLA" + name
            # "Matte Dark Grey"), others as a material code of their own
            # (e.g. "PLA+WOOD" instead of "PLA" + name "Wood …") - so
            # check both ways. The material code comparison ignores
            # hyphen/underscore/dot/plus/space (feedback from Peter,
            # 2026-11-25: an own material "PETG CF" found no colors,
            # because SpoolmanDB writes "PETG-CF" for it - only for this
            # color comparison, the otherwise strict master data matching
            # stays exact).
            if normalisiert(eintrag.material) == material_normalisiert:
                return True
            return eintrag.material == basis and (not zusatz or zusatz in eintrag.name.lower())

        eintraege = [e for e in eintraege if _material_passt(e)]
    gesehen: set[tuple[str, str]] = set()
    farben = []
    for eintrag in eintraege:
        if not eintrag.color_hex:
            continue
        schluessel = (eintrag.name.lower(), eintrag.color_hex.lower())
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        farben.append({"name": eintrag.name, "hex": f"#{eintrag.color_hex}"})
    farben.sort(key=lambda f: f["name"].lower())
    return {"farben": farben}


@router.get("/api/material-beschreibung")
def material_beschreibung_vorschlag(name: str) -> dict:
    """Fetch a short description from Wikipedia, only as a suggestion
    (E-62).

    Only useful for base materials - manufacturer-specific variants have
    no free, structured source (cf. O-17 for product photos). Does not
    search blindly for the typed name: short abbreviations like "PLA"
    often hit a wrong disambiguation page on Wikipedia (e.g. the surname
    „Pla“, feedback 2026-11-13). Instead a fixed mapping
    (MATERIAL_WIKIPEDIA_TITLES); no entry → no suggestion, rather nothing
    than something wrong.
    """
    import urllib.error
    import urllib.request
    from urllib.parse import quote

    title = MATERIAL_WIKIPEDIA_TITLES.get(name.strip().lower())
    if title is None:
        return {"description": None, "source_url": None}

    url = f"https://de.wikipedia.org/api/rest_v1/page/summary/{quote(title)}"
    request_obj = urllib.request.Request(
        url, headers={"User-Agent": "FilamentDepot/0.10 (self-hosted)"}
    )
    try:
        with urllib.request.urlopen(request_obj, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return {"description": None, "source_url": None}

    return {
        "description": data.get("extract") or None,
        "source_url": (data.get("content_urls") or {}).get("desktop", {}).get("page"),
    }
