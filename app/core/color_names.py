"""Rough mapping of common color names to a hex value.

Only a suggestion for the color field when creating a sort by hand,
so that "Schwarz" (black) does not stay gray by accident (see feedback
from 2026-11-13). The color name itself always remains the authoritative
text (A-67) - this is only a help, not a translation.
"""

from __future__ import annotations

COLOR_NAME_HINTS: dict[str, str] = {
    "schwarz": "#1a1a1a",
    "weiß": "#f5f5f5",
    "weiss": "#f5f5f5",
    "grau": "#808080",
    "rot": "#c0392b",
    "orange": "#e67e22",
    "gelb": "#f1c40f",
    "grün": "#27ae60",
    "gruen": "#27ae60",
    "blau": "#2e6da4",
    "hellblau": "#5dade2",
    "dunkelblau": "#1a3e6e",
    "lila": "#8e44ad",
    "violett": "#8e44ad",
    "pink": "#e91e8c",
    "rosa": "#f4a6c6",
    "braun": "#795548",
    "beige": "#d2b48c",
    "silber": "#c0c0c0",
    "gold": "#d4af37",
    "kupfer": "#b87333",
    "transparent": "#e0e0e0",
    "natur": "#e8dcc0",
}
