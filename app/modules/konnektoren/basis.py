"""Common interface for connectors of the stock update kind
(O-28/E-105).

A connector receives the raw data of its source (e.g. an uploaded file)
and returns a list of `StagingVorschlag` - pure parsing, no database
access. Writing into the shared staging table (including duplicate
detection via the source reference) is done by `vorschlaege_speichern`,
not by the connector itself.

Checklist for a new connector:
1. A file of its own in this package with a function/class that carries
   `name` (connector identifier, e.g. "bambu_bestellmail") and turns raw
   data into a list of `StagingVorschlag` - no side effects.
2. A route (in router.py of this package) calls the connector and hands
   the result to `vorschlaege_speichern`. If the mail inbox should be able
   to select it: enter it in verzeichnis.py.
3. The actual takeover into real master data (create product/rolls)
   only happens through a deliberate action in the review step, never
   automatically on import.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import StagingEntry


@dataclass
class StagingVorschlag:
    """An item recognized by the connector, not saved yet."""

    quellenverweis: str
    rohtitel: str
    payload: dict[str, Any] = field(default_factory=dict)


class Konnektor(Protocol):
    """Interface that every connector of this kind fulfills."""

    name: str

    def verarbeiten(self, rohdaten: bytes) -> list[StagingVorschlag]: ...


def vorschlaege_speichern(
    session: Session, connector: str, vorschlaege: list[StagingVorschlag]
) -> int:
    """Writes new staging rows, skips already known ones (same connector +
    source reference) - importing the same file again therefore creates
    no duplicates. Returns the number of newly created rows."""
    anzahl = 0
    for vorschlag in vorschlaege:
        vorhanden = session.execute(
            select(StagingEntry.id).where(
                StagingEntry.connector == connector,
                StagingEntry.source_ref == vorschlag.quellenverweis,
            )
        ).first()
        if vorhanden is not None:
            continue
        session.add(
            StagingEntry(
                connector=connector,
                source_ref=vorschlag.quellenverweis,
                raw_label=vorschlag.rohtitel,
                payload=vorschlag.payload,
            )
        )
        anzahl += 1
    session.commit()
    return anzahl
