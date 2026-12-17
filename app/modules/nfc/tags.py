"""Which tag is assigned to which roll (A-11).

The tables themselves (Tag, TagAssignment) are part of the core data
model: assignments stay stored and visible while the NFC module is off.
These queries are used by the NFC pages, by the roll page of the core and
by the list of rolls that still need a tag (label module).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Item, TagAssignment
from app.models.item import Status


def aktive_tag_zuweisung(session: Session, item_id: int) -> TagAssignment | None:
    """The currently open tag→roll entry, if there is one (A-11)."""
    return session.execute(
        select(TagAssignment).where(
            TagAssignment.item_id == item_id, TagAssignment.unassigned_at.is_(None)
        )
    ).scalars().first()


def aktive_zuweisung_fuer_tag(session: Session, tag_id: str) -> TagAssignment | None:
    """Where a tag (by its ID) is currently assigned, if at all."""
    return session.execute(
        select(TagAssignment).where(
            TagAssignment.tag_id == tag_id, TagAssignment.unassigned_at.is_(None)
        )
    ).scalars().first()


_ROLLEN_PFAD = re.compile(r"^/rollen/(\d+)/?$")


@dataclass
class GelesenerTag:
    """What a tag read in the browser stands for here.

    status: "rolle" (assigned to `zuweisung.item_id`), "unbekannt" (no
    roll here has this tag right now) or "andere_installation" (written by
    another installation, `fremde_adresse` names it)."""

    status: str
    zuweisung: TagAssignment | None = None
    fremde_adresse: str | None = None


def gelesenen_tag_aufloesen(session: Session, tag_id: str, adresse: str, host: str) -> GelesenerTag:
    """Find the roll for a tag that was just read (E-278, E-288).

    `adresse` is the address written on the tag (E-279). A tag written by
    another installation (e.g. a test next to the real one) may carry an
    ID that happens to be known here for another roll. So: the address
    names another host AND does not lead to the very roll the ID names
    here -> "andere_installation". Same host, or ID and roll number agree
    (the same installation under a second name, e.g. localhost) -> by the
    ID. No address (USB helper older than version 3) -> by the ID alone.
    `host` is the Host header of the request."""
    tag_id = tag_id.strip()
    zuweisung = aktive_zuweisung_fuer_tag(session, tag_id) if tag_id else None
    ziel = urlparse(adresse.strip()) if adresse.strip() else None
    if ziel is not None and ziel.netloc and ziel.netloc.lower() != host.lower():
        treffer = _ROLLEN_PFAD.match(ziel.path)
        passt = zuweisung is not None and treffer is not None and int(treffer.group(1)) == zuweisung.item_id
        if not passt:
            return GelesenerTag("andere_installation", fremde_adresse=f"{ziel.scheme}://{ziel.netloc}")
    if zuweisung is None:
        # A foreign tag, an empty one, or one whose roll got another tag.
        return GelesenerTag("unbekannt")
    return GelesenerTag("rolle", zuweisung=zuweisung)


def items_ohne_tag(session: Session) -> set[int]:
    """IDs of the (not used up) rolls without an active tag assignment -
    e.g. because they were created on the PC, where no NFC tag can be
    written (feedback from Peter, 2026-11-25)."""
    zugeordnet = select(TagAssignment.item_id).where(TagAssignment.unassigned_at.is_(None))
    return set(
        session.execute(
            select(Item.id).where(Item.status != Status.CONSUMED, Item.id.not_in(zugeordnet))
        ).scalars().all()
    )
