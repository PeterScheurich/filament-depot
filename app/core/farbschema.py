"""Own colour schemes (E-282): from three base colours to the full set of
colour variables of style.css, and the contrast of every pair that matters.

One place for this, used by the page that delivers the CSS of the
schemes (base.html, via the template context), by the preview while a
scheme is edited, and by the check before saving.

The rules of the derivation:
- background and text are taken as chosen;
- secondary text, lines and field borders are text mixed into the
  background, just as far as their minimum contrast needs (4.5:1, 2:1,
  3:1) - so they stay readable on any background;
- the button face is the accent lightly mixed into the background, its
  border (and the border "in use") the accent itself, pushed towards the
  text colour if it does not reach 3:1;
- warning, success and error carry meaning and keep the fixed colours of
  the light or dark scheme of style.css, depending on how light the
  background is.
"""

from __future__ import annotations

import re
from pathlib import Path

HEX = re.compile(r"^#[0-9a-f]{6}$")

# Minimum contrast (WCAG 2.2 AA): text 4.5:1, borders of controls 3:1.
MIN_TEXT = 4.5
MIN_RAHMEN = 3.0
# Lines between rows are decoration, not a control; the light scheme has 2.1:1.
MIN_LINIE = 2.0

# The base colours of the fixed schemes - the templates for a new one.
VORLAGEN: dict[str, tuple[str, str, str]] = {
    "hell": ("#ffffff", "#1a1a1a", "#6389cc"),
    "dunkel": ("#121212", "#f2f2f2", "#6f93d6"),
    "hell-kontrast": ("#ffffff", "#000000", "#00379e"),
    "dunkel-kontrast": ("#000000", "#ffffff", "#9cbcff"),
}

# Link colours are drawn by the browser after color-scheme, not by our
# variables (see style.css, E-207) - measured all the same.
LINK = {False: "#0000ee", True: "#9e9eff"}

_STIL = Path(__file__).resolve().parent.parent / "static" / "style.css"
_FESTE = ("--warning-bg", "--text-warning", "--success-bg", "--text-success", "--error-bg", "--text-error")


def _feste_farben() -> dict[bool, dict[str, str]]:
    """Warning, success, error of the light and the dark scheme, read from
    style.css - so they are written down in one place only."""
    stil = _STIL.read_text(encoding="utf-8")
    ergebnis = {}
    for dunkel, thema in ((False, "hell"), (True, "dunkel")):
        start = stil.index(f'html[data-theme="{thema}"]')
        block = stil[start : stil.index("}", start)]
        werte = dict(re.findall(r"(--[a-z-]+):\s*([^;]+);", block))
        ergebnis[dunkel] = {name: werte[name] for name in _FESTE}
    return ergebnis


FESTE_FARBEN = _feste_farben()


def gueltig(wert: str) -> str | None:
    """A colour as stored ("#rrggbb", small letters), or None."""
    wert = (wert or "").strip().lower()
    if re.fullmatch(r"[0-9a-f]{6}", wert):
        wert = "#" + wert
    return wert if HEX.fullmatch(wert) else None


def _rgb(farbe: str) -> tuple[int, int, int]:
    return tuple(int(farbe[i : i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def _hex(rgb) -> str:
    return "#" + "".join(f"{round(x):02x}" for x in rgb)


def mischen(a: str, b: str, anteil_b: float) -> str:
    return _hex([x * (1 - anteil_b) + y * anteil_b for x, y in zip(_rgb(a), _rgb(b))])


def _leuchtdichte(farbe: str) -> float:
    def kanal(x: int) -> float:
        x /= 255
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4

    r, g, b = (kanal(x) for x in _rgb(farbe))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def kontrast(a: str, b: str) -> float:
    """Contrast ratio after WCAG 2.2, 1.0 to 21.0."""
    hell, dunkel = sorted((_leuchtdichte(a), _leuchtdichte(b)), reverse=True)
    return (hell + 0.05) / (dunkel + 0.05)


def ist_dunkel(bg: str) -> bool:
    """Dark background: white text stands out more on it than black."""
    return kontrast(bg, "#ffffff") >= kontrast(bg, "#000000")


def _bis_ziel(von: str, nach: str, start: float, ziel: float, gegen: str) -> str:
    """Mixes `nach` into `von` from the share `start` on, until the result
    reaches `ziel` against `gegen`; `nach` itself if no mixture does."""
    for schritt in range(round(start * 50), 51):
        farbe = mischen(von, nach, schritt / 50)
        if kontrast(farbe, gegen) >= ziel:
            return farbe
    return nach


def ableiten(bg: str, text: str, akzent: str) -> dict[str, str]:
    """All colour variables of a scheme from its three base colours."""
    dunkel = ist_dunkel(bg)
    rahmen = akzent if kontrast(akzent, bg) >= MIN_RAHMEN else _bis_ziel(akzent, text, 0.0, MIN_RAHMEN, bg)
    return {
        "--bg": bg,
        "--text-primary": text,
        "--text-secondary": _bis_ziel(bg, text, 0.6, MIN_TEXT, bg),
        "--border-strong": _bis_ziel(bg, text, 0.15, MIN_LINIE, bg),
        "--button-bg": mischen(bg, akzent, 0.18),
        "--button-bg-hover": mischen(bg, akzent, 0.3),
        "--button-border": rahmen,
        "--field-border": _bis_ziel(bg, text, 0.3, MIN_RAHMEN, bg),
        **FESTE_FARBEN[dunkel],
        "--accent": rahmen,
    }


def messungen(variablen: dict[str, str]) -> list[dict]:
    """The pairs that decide whether a scheme is readable, measured.
    `sperrt`: the scheme cannot be saved below the minimum - text on the
    background; otherwise the way back would not be readable either.
    Warning, success, error: the lower of "on its own face" and "on the
    page", as both occur."""
    bg = variablen["--bg"]
    link = LINK[ist_dunkel(bg)]

    def zwei(vorn: str, hinten: str) -> float:
        return min(kontrast(variablen[vorn], variablen[hinten]), kontrast(variablen[vorn], bg))

    paare = [
        ("text", kontrast(variablen["--text-primary"], bg), MIN_TEXT, True),
        ("nebentext", kontrast(variablen["--text-secondary"], bg), MIN_TEXT, False),
        ("knopf_text", kontrast(variablen["--text-primary"], variablen["--button-bg"]), MIN_TEXT, False),
        ("link", kontrast(link, bg), MIN_TEXT, False),
        ("knopf_rahmen", kontrast(variablen["--button-border"], bg), MIN_RAHMEN, False),
        ("feld_rahmen", kontrast(variablen["--field-border"], bg), MIN_RAHMEN, False),
        ("warnung", zwei("--text-warning", "--warning-bg"), MIN_TEXT, False),
        ("erfolg", zwei("--text-success", "--success-bg"), MIN_TEXT, False),
        ("fehler", zwei("--text-error", "--error-bg"), MIN_TEXT, False),
    ]
    return [
        {"name": name, "wert": round(wert, 1), "minimum": minimum, "reicht": round(wert, 2) >= minimum, "sperrt": sperrt}
        for name, wert, minimum, sperrt in paare
    ]


def css(schema_id: int, bg: str, text: str, akzent: str) -> str:
    """The rule a page carries for one scheme: html[data-theme="eigen-3"].
    Only validated colours get here, so nothing of it can leave the rule."""
    farben = [gueltig(f) for f in (bg, text, akzent)]
    if None in farben:
        return ""
    variablen = ableiten(*farben)  # type: ignore[arg-type]
    zeilen = "".join(f"{name}:{wert};" for name, wert in variablen.items() if HEX.fullmatch(wert))
    schema = "dark" if ist_dunkel(farben[0]) else "light"  # type: ignore[arg-type]
    return f'html[data-theme="eigen-{int(schema_id)}"]{{color-scheme:{schema};{zeilen}}}'
