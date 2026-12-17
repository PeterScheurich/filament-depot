"""Helpers around a single roll that the core and the modules share."""

from __future__ import annotations

from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.sprache import t
from app.core.web import hole_oder_404, redirect_with_error
from app.models import Item
from app.models.item import Status


def rolle_oder_404(session: Session, item_id: int) -> Item:
    item = hole_oder_404(session, Item, item_id, t("fehler.rolle_nicht_gefunden"))
    return item


def verbraucht_abgelehnt(item: Item) -> RedirectResponse | None:
    """A consumed roll is history and is not changed any more (E-259,
    O-69): the roll page shows its actions locked, and the server refuses
    them the same way - back to the roll page with the reason. Returns
    None for a roll that may still be changed."""
    if item.status != Status.CONSUMED:
        return None
    return redirect_with_error(f"/rollen/{item.id}", t("fehler.rolle_verbraucht"))
