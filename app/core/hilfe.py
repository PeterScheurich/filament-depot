"""In-program help (E-147).

The chapters are Markdown files under app/hilfe/<language>/ and are
versioned with the code - so the help always matches the installed
version. One chapter = one file, its file name (without .md) is the
address under /hilfe/<name>, the first line `# …` is the title. A
leading number in the file name (e.g. `10-begriffe.md`) only sets the
order and does not appear in the address.

Languages (E-52): German is the reference - which chapters exist and in
which order is read from app/hilfe/de/. A chapter is shown in the language
of the page if a file of the same name lies in app/hilfe/<language>/,
otherwise in German. So a translation uses the same file names, and the
address of a chapter is the same in every language.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import markdown
from markdown.extensions.nl2br import Nl2BrExtension

from app.core.symbole import symbole_einsetzen

from app.core.sprache import SPRACHEN, STANDARD, aktuelle_sprache

HILFE_DIR = Path(__file__).resolve().parent.parent / "hilfe"

_REIHENFOLGE_PRAEFIX = re.compile(r"^\d+-")

# Maintained in one place, also for Markdown files outside the help
# (e.g. nfc-pc-helfer/README.md, E-182) - otherwise the extensions drift
# apart, as "fenced_code" once did (code blocks with ```language stayed
# unformatted running text, feedback from Peter, 2026-11-26).
MARKDOWN_ERWEITERUNGEN = ["tables", "fenced_code"]


def markdown_html(text: str, zeile_fuer_zeile: bool = False) -> str:
    # The texts write a symbol as its character (💾); the page shows the
    # drawing the buttons show (E-257).
    erweiterungen = MARKDOWN_ERWEITERUNGEN + ([Nl2BrExtension()] if zeile_fuer_zeile else [])
    return symbole_einsetzen(markdown.markdown(text, extensions=erweiterungen))


@dataclass(frozen=True)
class Kapitel:
    name: str
    titel: str
    datei: Path


def _titel(text: str, ersatz: str) -> str:
    for zeile in text.splitlines():
        if zeile.startswith("# "):
            return zeile[2:].strip()
    return ersatz


def kapitel_liste(sprache: str | None = None) -> list[Kapitel]:
    """The chapters in the language of the current request (or the one
    given); a chapter without a file in that language comes in German."""
    ordner = HILFE_DIR / STANDARD
    if not ordner.is_dir():
        return []
    uebersetzt = HILFE_DIR / (sprache or aktuelle_sprache())
    ergebnis = []
    for datei in sorted(ordner.glob("*.md")):
        name = _REIHENFOLGE_PRAEFIX.sub("", datei.stem)
        if (uebersetzt / datei.name).is_file():
            datei = uebersetzt / datei.name
        ergebnis.append(Kapitel(name, _titel(datei.read_text(encoding="utf-8"), name), datei))
    return ergebnis


def kapitel_html(name: str) -> tuple[str, str] | None:
    """(title, HTML) of a chapter, or None. Only names from the real
    file list are accepted - so an address like /hilfe/../… cannot read
    any other file."""
    for kapitel in kapitel_liste():
        if kapitel.name == name:
            text = kapitel.datei.read_text(encoding="utf-8")
            # Leichte Sprache: one sentence per line (E-306) - a line
            # break in the file is one on the page, so the rule does not
            # hang on invisible trailing spaces.
            sprache = SPRACHEN.get(kapitel.datei.parent.name)
            return kapitel.titel, markdown_html(text, bool(sprache and sprache.zeile_fuer_zeile))
    return None
