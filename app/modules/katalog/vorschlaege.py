"""What the catalogue suggests for the own master data.

Used by pages of the core (list of manufacturers and materials, form for a
new sort), which offer these suggestions only while the catalogue module
is switched on, and by the pages of the module itself (router.py).
"""

from __future__ import annotations

from collections.abc import Callable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.module_flags import modul_aktiv
from app.core.sprache import t
from app.models import Manufacturer, Material, SpoolType
from app.modules.katalog import source


def katalog_vorausfuellung(session: Session, eintrag: source.KatalogEintrag) -> dict:
    """Prepare the values of a catalogue entry for the sort form (E-65).

    Manufacturer/material are only preselected if the name matches
    existing master data exactly (ignoring upper/lower case) - otherwise
    the selection stays empty, so nothing is assigned wrongly (E-57/E-59:
    choose from the list instead of free assignment).
    """
    manufacturer = session.execute(
        select(Manufacturer).where(func.lower(Manufacturer.name) == eintrag.manufacturer.lower())
    ).scalar_one_or_none()
    material = session.execute(
        select(Material).where(func.lower(Material.name) == eintrag.material.lower())
    ).scalar_one_or_none()
    # Only suggest a spool type if an existing one matches the catalogue
    # empty weight exactly - otherwise rather leave it open than assign it
    # wrongly (same rule as for manufacturer/material, E-57/E-59).
    spool_type = None
    if eintrag.spool_weight:
        spool_type = session.execute(
            select(SpoolType).where(SpoolType.empty_weight_g == eintrag.spool_weight)
        ).scalars().first()
    return {
        "manufacturer_id": manufacturer.id if manufacturer else None,
        "material_id": material.id if material else None,
        "name": eintrag.material,
        "color_name": eintrag.name,
        "color_hex": f"#{eintrag.color_hex}" if eintrag.color_hex else None,
        "diameter_mm": eintrag.diameter or 1.75,
        "net_weight_g": int(eintrag.weight) if eintrag.weight else 1000,
        "spool_type_id": spool_type.id if spool_type else None,
        "spool_weight": eintrag.spool_weight,
        "extruder_temp_min_c": eintrag.extruder_temp_min,
        "extruder_temp_max_c": eintrag.extruder_temp_max,
        "bed_temp_min_c": eintrag.bed_temp_min,
        "bed_temp_max_c": eintrag.bed_temp_max,
        "quelle_bezeichnung": t("modul.katalog.quelle"),
        "quelle_hersteller": eintrag.manufacturer,
        "quelle_material": eintrag.material,
        "katalog_id": eintrag.id,
    }


def katalog_fehlende_namen(katalog_namen: list[str], vorhandene_namen: set[str]) -> list[str]:
    return [name for name in katalog_namen if name.lower() not in vorhandene_namen]


def katalog_namensvorschlaege(
    session: Session, katalog_namen: Callable[[], list[str]], vorhandene_namen: set[str]
) -> list[str]:
    """Catalogue names that do not exist as master data yet - empty if the
    catalogue module is off or SpoolmanDB is not reachable."""
    if not modul_aktiv(session, "katalog"):
        return []
    try:
        return katalog_fehlende_namen(katalog_namen(), vorhandene_namen)
    except source.KatalogNichtErreichbar:
        return []


def katalog_vorschlaege_nachladen(session: Session) -> bool:
    """Whether the catalogue suggestions are delivered afterwards, instead
    of making the whole page wait for the SpoolmanDB download (E-146)."""
    return modul_aktiv(session, "katalog") and source.muss_laden()
