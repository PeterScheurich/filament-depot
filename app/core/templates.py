"""Shared Jinja2Templates instance, so that modules (E-36) can also reach
the same templates/the same autoescape setting as app/main.py without a
circular import."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from starlette.requests import Request

from app.core.db import engine
from app.core.sprache import t, vorlagen_kontext
from app.core.symbole import symbol, zustand
from app.core.verwendung import verwendete_ids
from app.core.web import menue_bereich
from app.version import VERSION
from app.core.zeitformat import alter_text, datum_text, datum_zeit_text

BASE_DIR = Path(__file__).resolve().parent.parent


def _modul_kontext(request: Request) -> dict:
    """Which modules are active, automatically available in every
    template (E-36/O-36) - applies to the whole installation, not per
    device, hence from the database instead of from localStorage like
    theme/font size. Also supplies the logged-in user (E-111) if the
    login is active - likewise available everywhere automatically,
    without every route having to request it separately."""
    from app.core.module_flags import menue, modul_status
    from app.models.user import Rolle
    from app.modules.anmeldung.auth import (
        FUER_NUR_LESEN_OFFEN,
        SITZUNGS_COOKIE,
        _aktive_sitzung,
    )

    with Session(engine) as session:
        status = modul_status(session)
        angemeldeter_benutzer = None
        if status["anmeldung"]:
            token = request.cookies.get(SITZUNGS_COOKIE)
            if token:
                sitzung = _aktive_sitzung(session, token)
                if sitzung is not None and sitzung.user.aktiv:
                    angemeldeter_benutzer = sitzung.user
        # One variable "<key>_aktiv" per module (nfc_aktiv, katalog_aktiv,
        # anmeldung_aktiv, ...), generated from the list of modules (E-214) -
        # a new module gets its variable without a change here.
        kontext: dict = {f"{key}_aktiv": aktiv for key, aktiv in status.items()}
        kontext["modul_menue"] = menue(status)
        # The entry of the menu to mark: the area this page lies in (E-267).
        kontext["menue_aktiv"] = menue_bereich(
            request.url.path,
            ["/", "/rollen", "/wareneingang", "/hilfe", "/einstellungen"]
            + [punkt["adresse"] for punkt in kontext["modul_menue"]],
        )
        kontext["angemeldeter_benutzer"] = angemeldeter_benutzer
        # Own colour schemes (E-282): every page carries their rules in its
        # head, so a device that has chosen one shows it from the first
        # paint on; the page "Darstellung" lists them.
        from app.farbschemata import eigene_schemata

        kontext["eigene_schemata"] = eigene_schemata(session)
        # An account that may only read: base.html locks everything that
        # changes something and says why (E-259). The server refuses such
        # a request anyway (E-237); the two addresses that stay open are
        # the same list in both places.
        kontext["nur_lesen"] = (
            angemeldeter_benutzer is not None and angemeldeter_benutzer.rolle == Rolle.NUR_LESEN
        )
        kontext["nur_lesen_offen"] = sorted(FUER_NUR_LESEN_OFFEN)
        # Who may use what only an admin may: everybody while the login is
        # switched off, otherwise the admin accounts (as `admin_erforderlich`).
        kontext["ist_admin"] = not status["anmeldung"] or (
            angemeldeter_benutzer is not None and angemeldeter_benutzer.rolle == Rolle.ADMIN
        )
        # t("key") and the language of this request (E-221).
        kontext.update(vorlagen_kontext(request))
        return kontext


templates = Jinja2Templates(
    directory=BASE_DIR / "templates", context_processors=[_modul_kontext]
)
templates.env.filters["alter"] = alter_text
# The drawn symbol of a button: {{ symbol("loeschen") }} (E-257).
templates.env.globals["symbol"] = symbol
# The version of the app, shown on the settings page (E-269).
templates.env.globals["app_version"] = VERSION
# A yes/no state in a table: {{ zustand("haken", t("status.tag_zugewiesen")) }} (E-260).
templates.env.globals["zustand"] = zustand
# Entries of a list that are still in use: their bin is locked (E-264).
templates.env.globals["verwendete_ids"] = verwendete_ids
# Dates as written in the language of the page: {{ item.received_at | datum }}
templates.env.filters["datum"] = datum_text
templates.env.filters["datum_zeit"] = datum_zeit_text


def menge_text(wert: float) -> str:
    """An amount as people write it: "640" instead of "640.0", and one
    decimal with the separator of the language ("12,5" / "12.5")."""
    if float(wert).is_integer():
        return str(int(wert))
    return f"{wert:.1f}".replace(".", t("zahl.dezimaltrenner"))


# {{ item.remaining_amount | menge }}
templates.env.filters["menge"] = menge_text

# Browsers cache style.css hard; without a version suffix in the address
# a changed file often only shows up after a hard reload (noticed several
# times, most recently by Peter with a normal reload, 2026-11-14).
# The file time is appended automatically to the link in base.html, so
# the address changes with every change and the browser fetches the file
# anew, without anyone having to do anything manually.
_STYLE_CSS_PATH = BASE_DIR / "static" / "style.css"
try:
    templates.env.globals["css_version"] = int(_STYLE_CSS_PATH.stat().st_mtime)
except OSError:
    templates.env.globals["css_version"] = 0

# The same for the shared scripts (NFC E-278, table search E-294, default
# location O-92 ...): every .js file in static/, so a new one counts too.
try:
    templates.env.globals["js_version"] = max(
        int(pfad.stat().st_mtime) for pfad in (BASE_DIR / "static").glob("*.js")
    )
except (OSError, ValueError):
    templates.env.globals["js_version"] = 0

# Environment label (E-135): optionally set via an environment variable,
# so that with several installations running at the same time (e.g. a
# test next to the real one) it is recognizable at a glance which one
# you are on - without a value the behavior is unchanged (empty = no
# notice).
templates.env.globals["umgebungs_label"] = os.environ.get("FILAMENT_ENV_LABEL", "").strip() or None
