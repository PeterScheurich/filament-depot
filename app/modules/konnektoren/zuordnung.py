"""Matching a position found by a connector to the own master data.

Used by the connector pages (router.py) and by the form for a new sort in
the core, which can be opened pre-filled from such a position.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.sprache import t
from app.models import Manufacturer, Material, Product, StagingEntry


def sorte_vorschlag(session: Session, payload: dict) -> Product | None:
    """Best possible assignment of a staging row to an existing sort -
    only on an exact match (manufacturer+name+color, ignoring upper/lower
    case), otherwise leave empty instead of guessing (as with the
    catalogue connector, E-57/E-59)."""
    manufacturer_hint = payload.get("manufacturer_hint", "")
    material_hint = payload.get("material_hint", "")
    color_hint = payload.get("color_hint", "")
    return session.execute(
        select(Product).join(Manufacturer).where(
            func.lower(Manufacturer.name) == manufacturer_hint.lower(),
            func.lower(Product.name) == material_hint.lower(),
            func.lower(Product.color_name) == color_hint.lower(),
        )
    ).scalars().first()


def staging_diagnose(session: Session, payload: dict) -> dict:
    """Why there is no match - shows separately whether manufacturer and
    material already exist, instead of only "no matching sort" (feedback
    from Peter 2026-11-15: only visible after switching to the master
    data pages, it would be simpler to see it right here)."""
    manufacturer_hint = payload.get("manufacturer_hint", "")
    material_hint = payload.get("material_hint", "")
    hersteller_vorhanden = (
        session.execute(
            select(Manufacturer.id).where(func.lower(Manufacturer.name) == manufacturer_hint.lower())
        ).first()
        is not None
    )
    material_vorhanden = (
        session.execute(
            select(Material.id).where(func.lower(Material.name) == material_hint.lower())
        ).first()
        is not None
    )
    return {"hersteller_vorhanden": hersteller_vorhanden, "material_vorhanden": material_vorhanden}


def staging_vorausfuellung(session: Session, zeile: StagingEntry) -> dict:
    """Prepare the values of a staging row (connector import, O-28) for
    the sort form - the same restraint with manufacturer/material as with
    the catalogue takeover (only an exact match, E-57/E-59), so the
    interface does not have to be duplicated."""
    payload = zeile.payload
    manufacturer_hint = payload.get("manufacturer_hint", "")
    material_hint = payload.get("material_hint", "")
    color_hint = payload.get("color_hint", "")
    manufacturer = session.execute(
        select(Manufacturer).where(func.lower(Manufacturer.name) == manufacturer_hint.lower())
    ).scalar_one_or_none()
    material = session.execute(
        select(Material).where(func.lower(Material.name) == material_hint.lower())
    ).scalar_one_or_none()
    return {
        "manufacturer_id": manufacturer.id if manufacturer else None,
        "material_id": material.id if material else None,
        "name": material_hint,
        "color_name": color_hint,
        "color_hex": None,
        "diameter_mm": 1.75,
        "net_weight_g": int(payload.get("net_weight_g") or 1000),
        "spool_type_id": None,
        "spool_weight": None,
        "extruder_temp_min_c": None,
        "extruder_temp_max_c": None,
        "bed_temp_min_c": None,
        "bed_temp_max_c": None,
        "quelle_bezeichnung": t("modul.konnektoren.bambu.quelle"),
        "quelle_hersteller": manufacturer_hint,
        "quelle_material": material_hint,
        "katalog_id": None,
    }
