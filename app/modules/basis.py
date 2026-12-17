"""What a module tells the core about itself (E-36, E-214).

Every optional module lives in its own package below app/modules/ and
describes itself with one `Modul` object in its `modul.py`. The core reads
everything it needs from that description - the switch on the module page,
the menu entry, which pages are blocked while the module is off - so a new
module does not have to be wired in by hand in a dozen places.

Checklist for a new module:
1. Package app/modules/<key>/ with a modul.py that defines MODUL, and its
   texts in sprachen/de.toml (and the other languages): name, beschreibung,
   plus internet / seite / menue if the description below sets them.
2. Add it to the list in app/modules/__init__.py.
3. Its pages: a router in the package, included in app/main.py. Every
   address must match one of the patterns in `pfade` (a test checks this).
4. Help text in app/hilfe/de/25-module.md.
Nothing else: no database column, no change to the menu or the settings
pages.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Menuepunkt:
    """Entry in the main menu, shown while the module is on. Its text is
    the entry `menue` in the text files of the module."""

    adresse: str
    rang: int  # position in the menu, small numbers first


@dataclass(frozen=True)
class Modul:
    # No text for users in here (E-52): name, description and link texts
    # are in app/modules/<key>/sprachen/<language>.toml, read with the key
    # "modul.<key>.<entry>" - see text() below.
    key: str  # technical name, also the name of the package
    # State on a fresh installation. A module that calls the internet
    # starts switched off (E-270, checked by tests/test_module.py).
    standard_aktiv: bool

    # Addresses that belong to the module, as regular expressions matched
    # against the whole path. While the module is off, they all answer
    # "module is switched off" - enforced in one place (app/main.py), not in
    # every single page. An address claimed by several modules is only
    # blocked when all of them are off.
    pfade: tuple[str, ...] = ()

    menue: Menuepunkt | None = None
    # Address of the own page, linked from the module page (text: `seite`).
    seite: str | None = None
    # Set if the module cannot simply be ticked on the module page because
    # switching it on needs more (e.g. the login needs a first account).
    # Address of the page where it is set up and switched instead; that
    # address must stay reachable while the module is off, so it must not
    # match `pfade`.
    einrichtung: str | None = None
    # True if the module calls addresses on the internet; which ones is
    # said by the text `internet`.
    internet: bool = False
    # Keys of modules this one cannot work without.
    braucht: tuple[str, ...] = ()
    # Column of the old app_settings table that held the switch before
    # E-214; only read once, to carry the state over.
    alte_spalte: str | None = None

    def text(self, eintrag: str) -> str:
        """Key of one of the texts of this module, for t(...)."""
        return f"modul.{self.key}.{eintrag}"

    def noetige_texte(self) -> list[str]:
        """Keys this module must have in the German text file."""
        eintraege = ["name", "beschreibung"]
        eintraege += ["internet"] if self.internet else []
        eintraege += ["seite"] if self.seite else []
        eintraege += ["menue"] if self.menue else []
        return [self.text(eintrag) for eintrag in eintraege]
