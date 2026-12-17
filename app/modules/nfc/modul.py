from app.modules.basis import Modul

MODUL = Modul(
    key="nfc",
    standard_aktiv=True,
    pfade=(
        r"/rollen/\d+/tag-schreiben",
        r"/rollen/\d+/tag-loesen",
        r"/tags/finden",
        r"/tags/umschreiben",
        r"/einstellungen/nfc-pc-helfer(/.*)?",
        # Shared with the label module: the list of what still needs a tag
        # or a label.
        r"/etiketten",
    ),
    seite="/einstellungen/nfc-pc-helfer",
    alte_spalte="nfc_aktiv",
)
