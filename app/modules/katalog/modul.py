from app.modules.basis import Modul

MODUL = Modul(
    key="katalog",
    # Off on a new installation (E-270): nothing goes to the internet
    # unless the person decided so. The pages where the catalog helps
    # offer to switch it on. Installations that already have a stored
    # switch keep it.
    standard_aktiv=False,
    pfade=(
        r"/katalog(/.*)?",
        r"/(materialien|hersteller)/katalog-vorschlaege",
        r"/api/katalog-farben",
        # Short description of a base material, fetched from Wikipedia when
        # the button in the material form is pressed (E-220).
        r"/api/material-beschreibung",
    ),
    # No entry in the main menu (E-243): the catalog is only needed when a
    # filament is created, and the pages where that happens lead to it -
    # "Wareneingang", "Neue Sorte" and the open positions.
    seite="/katalog",
    internet=True,
    alte_spalte="katalog_aktiv",
)
