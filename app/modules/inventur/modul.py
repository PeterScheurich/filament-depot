from app.modules.basis import Modul

MODUL = Modul(
    key="inventur",
    # No internet, needs no other module: on for a new installation (E-275).
    standard_aktiv=True,
    pfade=(r"/inventur(/.*)?",),
    # No entry in the main menu: an inventory check is started from the
    # stock overview of its location (oberflaeche.md), and the roll pages
    # lead to it while one is running.
    seite="/inventur",
)
