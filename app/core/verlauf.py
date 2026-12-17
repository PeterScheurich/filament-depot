"""History of a roll (Verlauf je Rolle, E-285).

Two halves:

- `eintragen()` and its small helpers are called wherever a roll changes
  (create, unpack, move, remaining amount, ...). Every such place in the
  code calls it - `tests/test_verlauf.py` checks each action.
- `verlauf()` collects everything for the roll page, newest first: the
  rows of `item_event`, plus tag assignments and inventory finds, which
  have their own timestamps already and are not stored twice.

Who did something is deliberately not recorded (E-113).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.module_flags import modul_aktiv
from app.core.sprache import t, tk
from app.models.inventur import InventoryCheck, InventoryFind
from app.models.item import Item, SupplyType
from app.models.item_event import ItemEvent
from app.models.location import Location
from app.models.storage import Storage
from app.models.tag import TagAssignment

# Every kind of entry with its text. {alt} and {neu} are the values
# before and after.
ARTEN = {
    "erfasst": tk("verlauf.erfasst"),
    "ausgepackt": tk("verlauf.ausgepackt"),
    "verpackt": tk("verlauf.verpackt"),
    "verbraucht": tk("verlauf.verbraucht"),
    "umgelagert": tk("verlauf.umgelagert"),
    "lager": tk("verlauf.lager"),
    "restmenge": tk("verlauf.restmenge"),
    "lieferform": tk("verlauf.lieferform"),
    "etikett_gedruckt": tk("verlauf.etikett_gedruckt"),
}
LIEFERFORM_TEXT = {
    SupplyType.SPOOL.value: tk("begriffe.spule"),
    SupplyType.REFILL.value: tk("begriffe.nachfuellung"),
}


def eintragen(session: Session, item: Item, art: str, alt: str | None = None, neu: str | None = None) -> None:
    """Note one thing that happened to `item`, now. Committed together
    with the change itself by the caller."""
    assert art in ARTEN, art
    session.add(ItemEvent(item_id=item.id, kind=art, old_value=alt, new_value=neu))


def ort_text(session: Session, location_id: int | None, storage_id: int | None) -> str:
    """"Stuttgart" or "Stuttgart · Kiste 1" - the place as it is named now."""
    location = session.get(Location, location_id) if location_id else None
    storage = session.get(Storage, storage_id) if storage_id else None
    name = location.name if location else "?"
    return f"{name} · {storage.name}" if storage else name


def lager_text(session: Session, storage_id: int | None) -> str | None:
    storage = session.get(Storage, storage_id) if storage_id else None
    return storage.name if storage else None


def menge_text(menge: float | None, einheit: str | None) -> str | None:
    """"250 g" or "40 %" - as stored; the decimal separator of the page is
    put in when shown."""
    if menge is None:
        return None
    zahl = f"{menge:g}"
    return f"{zahl} {'%' if einheit == '%' else 'g'}"


@dataclass
class Eintrag:
    zeitpunkt: datetime
    text: str


def _wert(art: str, wert: str | None) -> str:
    if wert is None or wert == "":
        return t("verlauf.ohne_wert_lager") if art in ("lager", "umgelagert") else t("verlauf.ohne_wert")
    if art == "lieferform":
        return t(LIEFERFORM_TEXT[wert]) if wert in LIEFERFORM_TEXT else wert
    if art == "restmenge":
        return wert.replace(".", t("zahl.dezimaltrenner"))
    return wert


def verlauf(session: Session, item: Item) -> list[Eintrag]:
    """Everything that happened to the roll, newest first. Entries of a
    module that is switched off are left out, like the module itself."""
    eintraege: list[Eintrag] = []
    for zeile in session.execute(select(ItemEvent).where(ItemEvent.item_id == item.id)).scalars():
        if zeile.kind == "etikett_gedruckt" and not modul_aktiv(session, "etikettendruck"):
            continue
        if zeile.kind == "erfasst" and not zeile.new_value:
            text = t("verlauf.erfasst_ohne_ort")
        else:
            text = t(ARTEN[zeile.kind], alt=_wert(zeile.kind, zeile.old_value), neu=_wert(zeile.kind, zeile.new_value))
        eintraege.append(Eintrag(zeile.at, text))
    if modul_aktiv(session, "nfc"):
        for zuweisung in session.execute(select(TagAssignment).where(TagAssignment.item_id == item.id)).scalars():
            eintraege.append(Eintrag(zuweisung.assigned_at, t("verlauf.tag_zugewiesen", tag=zuweisung.tag_id)))
            if zuweisung.unassigned_at:
                # Moved to another roll (one step, same moment) or just
                # taken off this one (E-293: wrong roll, lost tag).
                weiter = session.execute(
                    select(TagAssignment.id).where(
                        TagAssignment.tag_id == zuweisung.tag_id,
                        TagAssignment.item_id != item.id,
                        TagAssignment.assigned_at >= zuweisung.unassigned_at - timedelta(minutes=1),
                        TagAssignment.assigned_at <= zuweisung.unassigned_at + timedelta(minutes=1),
                    )
                ).first()
                text = (
                    t("verlauf.tag_entfernt", tag=zuweisung.tag_id) if weiter
                    else t("verlauf.tag_geloest", tag=zuweisung.tag_id)
                )
                eintraege.append(Eintrag(zuweisung.unassigned_at, text))
    if modul_aktiv(session, "inventur"):
        # Only finished checks - a running one is shown on the page anyway.
        funde = session.execute(
            select(InventoryFind, InventoryCheck)
            .join(InventoryCheck, InventoryFind.check_id == InventoryCheck.id)
            .where(InventoryFind.item_id == item.id, InventoryCheck.finished_at.is_not(None))
        ).all()
        for fund, pruefung in funde:
            eintraege.append(Eintrag(fund.found_at, t("verlauf.inventur_gefunden", ort=pruefung.ort)))
    # Newest first; at the same moment, in the order they were noted.
    eintraege.sort(key=lambda e: e.zeitpunkt, reverse=True)
    return eintraege


def bestehende_rollen_nachtragen(session: Session) -> int:
    """Start-up step (migrationen.py): rolls from before the history get
    their entries from the timestamps they already have - recorded,
    unpacked, used up. Earlier moves and remaining amounts were never
    stored and stay missing. Only rolls without any entry; safe to run
    several times."""
    mit_verlauf = select(ItemEvent.item_id)
    anzahl = 0
    for item in session.execute(select(Item).where(Item.id.not_in(mit_verlauf))).scalars():
        session.add(ItemEvent(item_id=item.id, at=item.received_at, kind="erfasst"))
        if item.in_use_since:
            session.add(ItemEvent(item_id=item.id, at=item.in_use_since, kind="ausgepackt"))
        if item.consumed_at:
            session.add(ItemEvent(item_id=item.id, at=item.consumed_at, kind="verbraucht"))
        anzahl += 1
    return anzahl
