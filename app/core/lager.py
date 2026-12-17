"""Which storage a roll gets by default (E-142/E-143, E-291).

One place for the rule, used wherever a storage is preset or set by
itself: recording a roll, goods receipt, moving it to another location,
moving it from the inventory page, and the storage choice on the roll
page.

The rule: the storage set for the roll's base material at that location
(E-291), otherwise the default storage of the location, otherwise none.
Like the default storage before E-291, this does not ask whether the
storage function is on at that location - storages exist only where it
was on at some point.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Material, Product, Storage, StorageMaterialDefault


def basismaterial(product: Product | None) -> Material | None:
    """The base material of a sort: "PLA Silk+" counts as "PLA"."""
    if product is None or product.filament_detail is None:
        return None
    material = product.filament_detail.material
    if material is None:
        return None
    return material.base_material or material


def standard_lager(session: Session, location_id: int, product: Product | None = None) -> Storage | None:
    """The storage a roll of `product` gets at `location_id` by default."""
    basis = basismaterial(product)
    if basis is not None:
        eintrag = session.execute(
            select(StorageMaterialDefault).where(
                StorageMaterialDefault.location_id == location_id,
                StorageMaterialDefault.material_id == basis.id,
            )
        ).scalars().first()
        if eintrag is not None:
            lager = session.get(Storage, eintrag.storage_id)
            if lager is not None and lager.location_id == location_id:
                return lager
    return session.execute(
        select(Storage).where(Storage.location_id == location_id, Storage.is_default.is_(True))
    ).scalars().first()


def material_standards(session: Session) -> dict[int, dict[int, int]]:
    """All entries as {location_id: {base material id: storage id}} - for
    the pages that preset the storage in the browser (recording a roll)."""
    ergebnis: dict[int, dict[int, int]] = {}
    for eintrag in session.execute(select(StorageMaterialDefault)).scalars():
        ergebnis.setdefault(eintrag.location_id, {})[eintrag.material_id] = eintrag.storage_id
    return ergebnis
