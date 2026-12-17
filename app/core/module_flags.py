"""Which modules are switched on - the one place that answers this (E-214).

The switches live in the table `modul_status` (one row per module), so a
new module needs no change to the database structure. Everything else -
the pages, the menu, the block for pages of a module that is off - asks
here and never reads the table itself.
"""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.settings import AppSettings, ModulStatus
from app.modules import MODUL_JE_KEY, MODULE, Menuepunkt, Modul

_PFADE: dict[str, tuple[re.Pattern[str], ...]] = {
    modul.key: tuple(re.compile(muster) for muster in modul.pfade) for modul in MODULE
}


def eigene_schalter(session: Session) -> dict[str, bool]:
    """The switch of every module as it was set, without looking at the
    modules it needs. A module without a stored row has its default."""
    gespeichert = {zeile.key: zeile.aktiv for zeile in session.execute(select(ModulStatus)).scalars()}
    return {modul.key: gespeichert.get(modul.key, modul.standard_aktiv) for modul in MODULE}


def modul_status(session: Session) -> dict[str, bool]:
    """Whether each module is in effect: its own switch is on AND every
    module it needs is in effect too (the mail inbox is useless without
    the connectors that process what it finds)."""
    schalter = eigene_schalter(session)

    def wirksam(key: str) -> bool:
        return schalter[key] and all(wirksam(noetig) for noetig in MODUL_JE_KEY[key].braucht)

    return {modul.key: wirksam(modul.key) for modul in MODULE}


def modul_aktiv(session: Session, key: str) -> bool:
    return modul_status(session)[key]


def modul_setzen(session: Session, key: str, aktiv: bool) -> None:
    """Set the switch of one module. The caller commits."""
    if key not in MODUL_JE_KEY:
        raise KeyError(key)
    zeile = session.get(ModulStatus, key)
    if zeile is None:
        session.add(ModulStatus(key=key, aktiv=aktiv))
    else:
        zeile.aktiv = aktiv


def schalter_uebernehmen(session: Session) -> None:
    """At every start: give each module that has no row yet its state.

    For an installation from before E-214 that is what the old columns of
    `app_settings` say (carried over once; from then on they are ignored),
    otherwise the default of the module. The caller commits."""
    alt = session.get(AppSettings, 1)
    for modul in MODULE:
        if session.get(ModulStatus, modul.key) is not None:
            continue
        aktiv = modul.standard_aktiv
        if alt is not None and modul.alte_spalte:
            aktiv = bool(getattr(alt, modul.alte_spalte))
        session.add(ModulStatus(key=modul.key, aktiv=aktiv))
    session.flush()


def zustaendige_module(pfad: str) -> list[Modul]:
    """Modules the address belongs to (usually none or one)."""
    return [modul for modul in MODULE if any(muster.fullmatch(pfad) for muster in _PFADE[modul.key])]


def gesperrtes_modul(pfad: str, status: dict[str, bool]) -> Modul | None:
    """The module because of which the address must not be served now:
    it belongs to modules, and all of them are off. Otherwise None."""
    zustaendig = zustaendige_module(pfad)
    if zustaendig and not any(status[modul.key] for modul in zustaendig):
        return zustaendig[0]
    return None


def menue(status: dict[str, bool]) -> list[dict]:
    """Menu entries to show, each address once, in the order of `rang`:
    {"adresse": ..., "text": key of the text}.

    An entry is shown as long as its address is served - so the entry for
    /etiketten also stays while only the NFC module is on, which shares
    that list (tags still to be written)."""
    punkte: dict[str, tuple[Menuepunkt, Modul]] = {}
    for modul in MODULE:
        punkt = modul.menue
        if punkt is not None and gesperrtes_modul(punkt.adresse, status) is None:
            punkte.setdefault(punkt.adresse, (punkt, modul))
    return [
        {"adresse": punkt.adresse, "text": modul.text("menue")}
        for punkt, modul in sorted(punkte.values(), key=lambda paar: paar[0].rang)
    ]
