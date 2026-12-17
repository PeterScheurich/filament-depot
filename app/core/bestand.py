"""Stock per sort and location, counted from the rolls (A-62, E-43,
E-12: never stored as a number). Used by the stock overview and by the
API (E-286) - one calculation for both."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.item import Item, Status
from app.models.location import Location
from app.models.product import Product, StockSetting


def ist_offen(item: Item) -> bool:
    """An opened roll: in use, not packed any more. It counts towards the
    stock (E-12/E-20) - but not towards the minimum stock, as it may be
    nearly empty and one reorders for a supply (E-308)."""
    return item.status == Status.IN_USE


def bestand_zeilen(session: Session) -> list[dict]:
    """One row per sort+location, stock counted from the rolls (A-62, E-43).

    `stock` is every roll not consumed, `opened` the part of it in use.
    `below_minimum` compares only the packed rolls with the minimum stock
    (E-308) - the one place that decides it, for the overview and the API."""
    items = session.execute(
        select(Item).where(Item.status != Status.CONSUMED)
    ).scalars().all()
    counts: dict[tuple[int, int], int] = {}
    offen: dict[tuple[int, int], int] = {}
    for item in items:
        key = (item.product_id, item.location_id)
        counts[key] = counts.get(key, 0) + 1
        if ist_offen(item):
            offen[key] = offen.get(key, 0) + 1

    settings = {
        (s.product_id, s.location_id): s
        for s in session.execute(select(StockSetting)).scalars().all()
    }

    products = {p.id: p for p in session.execute(select(Product)).scalars().all()}
    locations = {l.id: l for l in session.execute(select(Location)).scalars().all()}

    rows = []
    for key in set(counts) | set(settings):
        product_id, location_id = key
        product = products.get(product_id)
        location = locations.get(location_id)
        if product is None or location is None:
            continue
        setting = settings.get(key)
        stock = counts.get(key, 0)
        opened = offen.get(key, 0)
        minimum_stock = setting.minimum_stock if setting else 0
        rows.append(
            {
                "product": product,
                "location": location,
                "stock": stock,
                "opened": opened,
                "packed": stock - opened,
                "minimum_stock": minimum_stock,
                "reorder_quantity": setting.reorder_quantity if setting else 0,
                "below_minimum": stock - opened < minimum_stock,
            }
        )
    rows.sort(
        key=lambda r: (r["product"].manufacturer.name, r["product"].name, r["location"].name)
    )
    return rows
