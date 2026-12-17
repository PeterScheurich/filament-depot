from app.modules.basis import Modul

MODUL = Modul(
    key="konnektoren",
    standard_aktiv=True,
    # Everything of this module is daily work and lies under "Wareneingang"
    # (E-240, E-242): the open positions, the same for every connector,
    # and one page per connector that takes in its data. Nothing of it
    # is set up, so nothing lies under the settings.
    pfade=(r"/wareneingang/positionen(/.*)?", r"/wareneingang/bambu-bestellmail(/.*)?"),
    seite="/wareneingang/positionen",
)
