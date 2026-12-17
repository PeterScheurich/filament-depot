from app.modules.basis import Menuepunkt, Modul

MODUL = Modul(
    key="etikettendruck",
    standard_aktiv=True,
    pfade=(
        r"/etiketten",
        r"/etiketten/.+",
        r"/rollen/\d+/etikett-offen",
    ),
    menue=Menuepunkt("/etiketten", rang=20),
    seite="/etiketten",
    alte_spalte="etikettendruck_aktiv",
)
