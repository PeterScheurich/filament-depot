"""Access to SpoolmanDB (E-22), fetched live instead of mirrored in a
table of our own (E-65).

The database is a single, publicly readable JSON file (no login, no
key). A short cache in memory only prevents the file of almost 6 MB from
being downloaded again on every filter change - it is no replacement for
the database table that was deliberately not introduced.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

SPOOLMANDB_URL = "https://donkie.github.io/SpoolmanDB/filaments.json"
CACHE_GUELTIGKEIT_SEKUNDEN = 600
# Upper limit for the whole download. The timeout of urlopen only applies
# to each single network step - a stalling download that never broke off
# completely would otherwise hang for any length of time (observed
# 2026-11-17).
GESAMT_ZEITLIMIT_SEKUNDEN = 30


class KatalogNichtErreichbar(Exception):
    """SpoolmanDB could not be fetched (network, timeout)."""


@dataclass(frozen=True)
class KatalogEintrag:
    id: str
    manufacturer: str
    name: str
    material: str
    color_hex: str | None
    weight: float | None
    diameter: float | None
    spool_weight: float | None
    extruder_temp_min: float | None
    extruder_temp_max: float | None
    bed_temp_min: float | None
    bed_temp_max: float | None


_cache: list[KatalogEintrag] | None = None
_cache_zeitpunkt: float = 0.0


def _bereich(range_feld: object, einzelwert: object) -> tuple[float | None, float | None]:
    """SpoolmanDB delivers temperatures sometimes as a range (list
    [min, max]), sometimes only as a single (average) value - bring both
    into a uniform (min, max), guess nothing if both are missing."""
    if isinstance(range_feld, list) and len(range_feld) == 2:
        return range_feld[0], range_feld[1]
    if isinstance(einzelwert, (int, float)):
        return einzelwert, einzelwert
    return None, None


def _abrufen() -> list[KatalogEintrag]:
    anfrage = urllib.request.Request(
        SPOOLMANDB_URL,
        headers={"User-Agent": "FilamentDepot/0.10 (self-hosted)"},
    )
    beginn = time.monotonic()
    try:
        with urllib.request.urlopen(anfrage, timeout=10) as antwort:
            teile = []
            while teil := antwort.read(256 * 1024):
                teile.append(teil)
                if time.monotonic() - beginn > GESAMT_ZEITLIMIT_SEKUNDEN:
                    raise TimeoutError("SpoolmanDB-Download dauert zu lange")
            rohdaten = json.loads(b"".join(teile).decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise KatalogNichtErreichbar(str(exc)) from exc

    ergebnis = []
    for eintrag in rohdaten:
        extruder_min, extruder_max = _bereich(
            eintrag.get("extruder_temp_range"), eintrag.get("extruder_temp")
        )
        bed_min, bed_max = _bereich(eintrag.get("bed_temp_range"), eintrag.get("bed_temp"))
        ergebnis.append(
            KatalogEintrag(
                id=eintrag["id"],
                manufacturer=eintrag["manufacturer"],
                name=eintrag["name"],
                material=eintrag["material"],
                color_hex=eintrag.get("color_hex"),
                weight=eintrag.get("weight"),
                diameter=eintrag.get("diameter"),
                spool_weight=eintrag.get("spool_weight"),
                extruder_temp_min=extruder_min,
                extruder_temp_max=extruder_max,
                bed_temp_min=bed_min,
                bed_temp_max=bed_max,
            )
        )
    return ergebnis


def muss_laden() -> bool:
    """Whether the next access first has to fetch SpoolmanDB (this takes a
    few seconds) - then the catalogue page shows a loading notice first,
    instead of apparently nothing happening in the browser."""
    ist_abgelaufen = (time.monotonic() - _cache_zeitpunkt) > CACHE_GUELTIGKEIT_SEKUNDEN
    return _cache is None or ist_abgelaufen


def eintraege(*, neu_laden: bool = False) -> list[KatalogEintrag]:
    """All catalogue entries, cached for a short time. Raises
    KatalogNichtErreichbar if SpoolmanDB is not reachable and there is no
    cache yet (not even an outdated one)."""
    global _cache, _cache_zeitpunkt
    if neu_laden or muss_laden():
        try:
            _cache = _abrufen()
        except KatalogNichtErreichbar:
            if _cache is None:
                raise
            # Rather keep using an outdated cache than show nothing at all
            # when SpoolmanDB is briefly unreachable - and only try again
            # after it expires, instead of delaying every page by the full
            # timeout.
        _cache_zeitpunkt = time.monotonic()
    return _cache


def eintrag_nach_id(eintrag_id: str) -> KatalogEintrag | None:
    for eintrag in eintraege():
        if eintrag.id == eintrag_id:
            return eintrag
    return None


def hersteller_liste() -> list[str]:
    return sorted({eintrag.manufacturer for eintrag in eintraege()}, key=str.casefold)


def material_liste() -> list[str]:
    return sorted({eintrag.material for eintrag in eintraege()}, key=str.casefold)


def gefiltert(
    hersteller: list[str] | None, material: list[str] | None
) -> list[KatalogEintrag]:
    daten = eintraege()
    if hersteller:
        hersteller_menge = set(hersteller)
        daten = [eintrag for eintrag in daten if eintrag.manufacturer in hersteller_menge]
    if material:
        material_menge = set(material)
        daten = [eintrag for eintrag in daten if eintrag.material in material_menge]
    return sorted(daten, key=lambda eintrag: (eintrag.manufacturer.casefold(), eintrag.name.casefold()))
