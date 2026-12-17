"""Connector: Bambu Lab order mail (.eml) → staging (O-28, first
connector for trying out the basic framework, E-105).

Reads an uploaded shipping/order mail from Bambu Lab, recognizes the
filament items in it (article name, color, supply type, weight,
quantity) and returns them as `StagingVorschlag`. Non-filament items
(e.g. accessories, mystery box contents) are deliberately not recognized
by the pattern and are left out - they have no "color (code) / supply
type / weight" pattern in the mail.

The mail itself does not stay retrievable for good (unlike the catalogue
kind, E-65) once it has been read - hence staging instead of a live
list.
"""

from __future__ import annotations

import email
import email.utils
import re
from dataclasses import dataclass

from app.modules.konnektoren.basis import StagingVorschlag

name = "bambu_bestellmail"

_BESTELLNUMMER_MUSTER = re.compile(r"\b([A-Z]{2}\d{15,22})\b")
_POSITION_MUSTER = re.compile(
    r'font-weight:700">([^<]+?)\s*×\s*(\d+)</span><br><br>'
    r'<span style="color:#777">([^<]+)</span>',
)
_DETAIL_MUSTER = re.compile(
    r"^(?P<farbe>.+?)\s*\((?P<code>\d+)\)\s*/\s*(?P<lieferform>.+?)\s*/\s*"
    r"(?P<menge_zahl>[\d.,]+)\s*(?P<einheit>kg|g)$",
    re.IGNORECASE,
)


@dataclass
class _Position:
    produktname: str
    anzahl: int
    farbe: str
    farbcode: str
    lieferform_roh: str
    supply_type: str | None
    net_weight_g: float


def _lieferform_erkennen(roh: str) -> str | None:
    """Only a preset (feedback from Peter, 2026-11-25: Bambu also writes
    "Nachfüllpackung", not only "Nachfüllung" - the user makes the final
    decision in the form anyway, see konnektor_bambu_uebernehmen)."""
    roh_klein = roh.lower()
    if "nachfüll" in roh_klein or "nachfuell" in roh_klein:
        return "refill"
    if "spul" in roh_klein or "spool" in roh_klein:
        return "spool"
    return None


def _mail_datum(nachricht: email.message.Message) -> str | None:
    """When the mail was sent, as ISO text - shown with the open positions
    so that an order can be told from another (E-240). None if the header
    is missing or cannot be read; never a guessed value."""
    try:
        return email.utils.parsedate_to_datetime(nachricht["Date"]).isoformat()
    except (TypeError, ValueError):
        return None


def _html_teil(nachricht: email.message.Message) -> str | None:
    for teil in nachricht.walk():
        if teil.get_content_type() == "text/html":
            payload = teil.get_payload(decode=True)
            if payload is None:
                continue
            return payload.decode(teil.get_content_charset() or "utf-8", errors="replace")
    return None


def _positionen_parsen(html: str) -> list[_Position]:
    positionen = []
    for produktname, anzahl, detail in _POSITION_MUSTER.findall(html):
        treffer = _DETAIL_MUSTER.match(detail.strip())
        if treffer is None:
            # No filament pattern recognized (e.g. accessories, mystery
            # box contents) - deliberately skipped, not guessed.
            continue
        menge_zahl = float(treffer["menge_zahl"].replace(",", "."))
        gewicht_g = menge_zahl * 1000 if treffer["einheit"].lower() == "kg" else menge_zahl
        positionen.append(
            _Position(
                produktname=produktname.strip(),
                anzahl=int(anzahl),
                farbe=treffer["farbe"].strip(),
                farbcode=treffer["code"],
                lieferform_roh=treffer["lieferform"].strip(),
                supply_type=_lieferform_erkennen(treffer["lieferform"]),
                net_weight_g=gewicht_g,
            )
        )
    return positionen


def verarbeiten(rohdaten: bytes) -> list[StagingVorschlag]:
    nachricht = email.message_from_bytes(rohdaten)
    html = _html_teil(nachricht)
    if html is None:
        return []
    mail_datum = _mail_datum(nachricht)
    bestellnummer_treffer = _BESTELLNUMMER_MUSTER.search(html)
    bestellnummer = bestellnummer_treffer.group(1) if bestellnummer_treffer else "unbekannt"

    vorschlaege = []
    for index, position in enumerate(_positionen_parsen(html)):
        rohtitel = (
            f"{position.produktname} × {position.anzahl} — {position.farbe} "
            f"({position.farbcode}) / {position.lieferform_roh} / "
            f"{position.net_weight_g:.0f} g"
        )
        vorschlaege.append(
            StagingVorschlag(
                quellenverweis=f"{bestellnummer}#{index}",
                rohtitel=rohtitel,
                payload={
                    "manufacturer_hint": "Bambu Lab",
                    "material_hint": position.produktname,
                    "color_hint": position.farbe,
                    "color_code": position.farbcode,
                    "supply_type": position.supply_type,
                    "quantity": position.anzahl,
                    "net_weight_g": position.net_weight_g,
                    "order_number": bestellnummer,
                    "mail_date": mail_datum,
                },
            )
        )
    return vorschlaege
