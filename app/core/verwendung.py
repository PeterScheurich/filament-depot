"""Which entries of the master data are still in use (E-264).

An entry that is in use cannot be deleted - the delete routes refuse it.
The lists show the bin of such an entry locked, with the reason above the
list, instead of asking "really delete?" and refusing afterwards. This
module answers the question for a whole list at once; it mirrors the
checks of the delete routes in app/main.py (tests/test_bearbeiten.py
holds the two together: locked in the list <=> refused by the server).
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import engine
from app.models import FilamentDetail, Item, Material, Product, StockSetting, Storage

# kind of list -> the columns that point to an entry of that kind
_VERWEISE = {
    "standorte": (Item.location_id, StockSetting.location_id, Storage.location_id),
    "lager": (Item.storage_id,),
    "materialien": (FilamentDetail.material_id, Material.base_material_id),
    "spulentypen": (FilamentDetail.spool_type_id,),
    "hersteller": (Product.manufacturer_id,),
    "sorten": (Item.product_id,),
}


def verwendete_ids(art: str) -> set[int]:
    """The ids of the entries of the list `art` that cannot be deleted
    right now. Templates call it: {% set verwendet = verwendete_ids("lager") %}"""
    ids: set[int] = set()
    with Session(engine) as session:
        for spalte in _VERWEISE[art]:
            ids.update(session.execute(select(spalte).where(spalte.is_not(None)).distinct()).scalars())
    return ids


def ist_verwendet(session: Session, art: str, eintrag_id: int) -> bool:
    """Whether the entry `eintrag_id` of the list `art` is in use - the
    check of the delete routes, with the same rules as verwendete_ids."""
    return any(
        session.execute(select(spalte).where(spalte == eintrag_id).limit(1)).first() is not None
        for spalte in _VERWEISE[art]
    )
