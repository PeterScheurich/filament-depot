from app.modules.basis import Modul

MODUL = Modul(
    key="mail_posteingang",
    standard_aktiv=False,
    # Setting up (mailboxes, rules) lies under the settings; running the
    # rules and choosing among the mails found is daily work and lies
    # under "Wareneingang" (E-242).
    pfade=(r"/einstellungen/posteingang(/.*)?", r"/wareneingang/postfach(/.*)?"),
    seite="/einstellungen/posteingang",
    internet=True,
    braucht=("konnektoren",),
    alte_spalte="mail_posteingang_aktiv",
)
