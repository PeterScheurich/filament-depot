"""The optional modules of the app (E-36, E-214).

The basic product (stock, sorts, rolls, master data) works without any of
them. Each module is a package of its own and describes itself in its
`modul.py` (see app/modules/basis.py for what that description contains
and for the checklist for a new module).

MODULE is the one list the core reads. It is written out by hand on
purpose - no automatic search through folders - so it stays readable which
modules an installation knows, and in which order they are shown.
"""

from __future__ import annotations

from app.modules.anmeldung.modul import MODUL as ANMELDUNG
from app.modules.basis import Menuepunkt, Modul
from app.modules.etikettendruck.modul import MODUL as ETIKETTENDRUCK
from app.modules.inventur.modul import MODUL as INVENTUR
from app.modules.katalog.modul import MODUL as KATALOG
from app.modules.konnektoren.modul import MODUL as KONNEKTOREN
from app.modules.mail_posteingang.modul import MODUL as MAIL_POSTEINGANG
from app.modules.nfc.modul import MODUL as NFC

MODULE: tuple[Modul, ...] = (
    NFC,
    ETIKETTENDRUCK,
    KATALOG,
    KONNEKTOREN,
    MAIL_POSTEINGANG,
    INVENTUR,
    ANMELDUNG,
)

MODUL_JE_KEY: dict[str, Modul] = {modul.key: modul for modul in MODULE}

__all__ = ["MODULE", "MODUL_JE_KEY", "Menuepunkt", "Modul"]
