from app.modules.basis import Modul

MODUL = Modul(
    key="anmeldung",
    standard_aktiv=False,
    pfade=(
        r"/anmelden",
        r"/abmelden",
        r"/passwort-setzen",
        r"/einstellungen/(benutzer|sitzungen)(/.*)?",
    ),
    # Switching on creates the first admin account, switching off asks for
    # the password - both happen on the own page of the module.
    einrichtung="/einstellungen/anmeldung",
    alte_spalte="login_aktiv",
)
