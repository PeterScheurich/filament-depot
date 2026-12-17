"""Where an inventory check stands (E-275) - used by its own page, by the
roll page and by the stock overview."""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Item
from app.models.inventur import InventoryCheck, InventoryFind
from app.models.item import Status


def laufende(session: Session) -> InventoryCheck | None:
    """The check that is running, if any - there is at most one."""
    return session.execute(
        select(InventoryCheck).where(InventoryCheck.finished_at.is_(None))
    ).scalars().first()


def letzte(session: Session, location_id: int) -> InventoryCheck | None:
    """The last finished check of a location."""
    return session.execute(
        select(InventoryCheck)
        .where(InventoryCheck.location_id == location_id, InventoryCheck.finished_at.is_not(None))
        .order_by(InventoryCheck.finished_at.desc())
    ).scalars().first()


@dataclass
class Auswertung:
    gebucht: list[Item] = field(default_factory=list)  # booked here (location or storage), not used up
    gefunden: list[Item] = field(default_factory=list)  # of those: found
    nicht_gefunden: list[Item] = field(default_factory=list)
    fremd: list[Item] = field(default_factory=list)  # found, but booked elsewhere
    verbraucht: list[Item] = field(default_factory=list)  # found, but booked as used up


def auswerten(session: Session, pruefung: InventoryCheck) -> Auswertung:
    """Sort the rolls of the location and the finds into the lists the
    page shows (A-74). Counted from the rolls as they are now, so a roll
    moved during the check is counted where it is booked now."""
    gefunden_ids = set(
        session.execute(select(InventoryFind.item_id).where(InventoryFind.check_id == pruefung.id)).scalars()
    )
    abfrage = select(Item).where(Item.location_id == pruefung.location_id, Item.status != Status.CONSUMED)
    if pruefung.storage_id is not None:
        # Check of one storage (E-279): a roll in another storage of the
        # same location counts as booked elsewhere.
        abfrage = abfrage.where(Item.storage_id == pruefung.storage_id)
    gebucht = session.execute(abfrage.order_by(Item.id)).scalars().all()
    ergebnis = Auswertung(gebucht=list(gebucht))
    for item in gebucht:
        (ergebnis.gefunden if item.id in gefunden_ids else ergebnis.nicht_gefunden).append(item)
    hier = {item.id for item in gebucht}
    for item_id in sorted(gefunden_ids - hier):
        item = session.get(Item, item_id)
        if item is None:
            continue
        (ergebnis.verbraucht if item.status == Status.CONSUMED else ergebnis.fremd).append(item)
    return ergebnis


def gehoert_dazu(pruefung: InventoryCheck, item: Item) -> bool:
    """Whether a roll is booked where the check looks: its location, and
    its storage when only one storage is checked (E-279)."""
    if item.location_id != pruefung.location_id:
        return False
    return pruefung.storage_id is None or item.storage_id == pruefung.storage_id


def ort_der_rolle(item: Item) -> str:
    """Where a roll is booked: "Keller" or "Werkstatt · Regal 2". A storage
    only counts while the location uses storages (E-143: it stays as the
    last known place when they are switched off)."""
    if item.storage and item.location.storage_enabled:
        return f"{item.location.name} · {item.storage.name}"
    return item.location.name


def zaehlen(session: Session, pruefung: InventoryCheck, item_id: int) -> None:
    """Note a roll as found - once, however often its page is opened."""
    schon = session.execute(
        select(InventoryFind.id).where(InventoryFind.check_id == pruefung.id, InventoryFind.item_id == item_id)
    ).first()
    if schon is None:
        session.add(InventoryFind(check_id=pruefung.id, item_id=item_id))
