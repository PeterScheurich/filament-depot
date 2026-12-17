"""Text helpers for matching own names against the catalogue.

Pure functions without access to the catalogue itself or to the internet -
they are also used while the catalogue module is switched off (the
connector page uses the search word for its link into the catalogue, which
it only shows while the catalogue is on).
"""

from __future__ import annotations


def katalog_suchwort(material_hint: str) -> str:
    """Keyword for the catalogue free-text search, taken from a material
    hint of the order mail (e.g. "PLA Wood" -> "Wood"): SpoolmanDB mostly
    does not list product lines like "Wood", "Silk+" or "Sparkle" as a
    material category of their own, only as part of the name - preselecting
    just the base material (E-125 idea, rejected on checking) would have
    wrongly shown "no entries" for "PLA Silk+", although SpoolmanDB files
    them under material="PLA"."""
    teile = material_hint.split(" ", 1)
    return teile[1] if len(teile) > 1 else ""


def material_normalisiert(text: str) -> str:
    """Ignore hyphen, underscore, dot, plus sign and space when comparing
    material names (feedback from Peter, 2026-11-25: an own material
    "PETG CF" found no catalogue colors, because SpoolmanDB writes
    "PETG-CF" for it). Meant only for the color suggestion (E-155/E-158) -
    the otherwise strict master data matching (E-57/E-59) stays exact, a
    match here does not mean the same sort was found in the sense of the
    master data."""
    ergebnis = text.lower()
    for zeichen in "-_.+ ":
        ergebnis = ergebnis.replace(zeichen, "")
    return ergebnis
