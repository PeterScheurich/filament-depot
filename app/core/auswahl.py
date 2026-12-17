"""Lists prepared for selection fields that several pages share."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Manufacturer, Material, Product, SpoolType


def produkt_gruppen(session: Session) -> list[dict]:
    """Sorts grouped by manufacturer, for an `<optgroup>` dropdown
    instead of one long list with the manufacturer name repeated
    before every entry (feedback from Peter, 2026-11-25: with many sorts
    the list becomes confusing; typing the first letters did not help
    either, because the manufacturer came first - it is now only
    shown as the group heading, the entry itself starts with the
    material)."""
    products = session.execute(
        select(Product)
        .join(Manufacturer)
        .order_by(
            func.lower(Manufacturer.name), func.lower(Product.name), func.lower(Product.color_name)
        )
    ).scalars().all()
    gruppen: dict[str, list[Product]] = {}
    for p in products:
        gruppen.setdefault(p.manufacturer.name, []).append(p)
    return [
        {
            "hersteller": hersteller,
            "produkte": [{"id": p.id, "label": f"{p.name}, {p.color_name}"} for p in produkte],
        }
        for hersteller, produkte in gruppen.items()
    ]


def nach_name(session: Session, modell, *bedingungen) -> list:
    """All entries of a master data table in alphabetical order, upper and
    lower case alike ("bambu" next to "Bambu"): manufacturers, locations,
    storages, materials, spool types (O-92 - before that the same query
    stood about 20 times). Spool types are named by their label.
    `bedingungen` narrows the list, e.g. the storages of one location."""
    spalte = modell.label if modell is SpoolType else modell.name
    abfrage = select(modell).where(*bedingungen).order_by(func.lower(spalte))
    return list(session.execute(abfrage).scalars().all())


def material_groups(session: Session) -> list[dict]:
    """Base materials grouped with their variants (E-62)."""
    materials = nach_name(session, Material)
    bases = [m for m in materials if m.is_base]
    variants_by_base: dict[int, list[Material]] = {}
    for m in materials:
        if not m.is_base:
            variants_by_base.setdefault(m.base_material_id, []).append(m)
    return [
        {"base": base, "variants": variants_by_base.get(base.id, [])} for base in bases
    ]


def vorhandene_materialnamen(session: Session) -> set[str]:
    return {name.lower() for name in session.execute(select(Material.name)).scalars()}
