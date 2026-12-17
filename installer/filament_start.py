"""Starts the installed app on Windows (E-269).

Run by the scheduled task the installer sets up, with the Python that
comes in the package: `python\\pythonw.exe filament_start.py`.

Where things are: the program in the folder of this file (replaced by
every update), everything that belongs to the installation in
`%PROGRAMDATA%\\Filament Depot` (never touched by an update):
`einstellungen.ini` (address and port, written by the installer),
`data\\` (the database) and `filament.log`.
"""

from __future__ import annotations

import configparser
import faulthandler
import os
import sys
import time
from pathlib import Path

PROGRAMM = Path(__file__).resolve().parent


def ordner() -> Path:
    """Folder of the installation; FILAMENT_INSTALL_DIR replaces it for a test."""
    eigener = os.environ.get("FILAMENT_INSTALL_DIR")
    if eigener:
        return Path(eigener)
    return Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "Filament Depot"


def einstellungen(basis: Path) -> tuple[str, int]:
    """Address and port. Without the file: this PC only, port 8000."""
    ini = configparser.ConfigParser()
    ini.read(basis / "einstellungen.ini", encoding="utf-8")
    host = ini.get("server", "host", fallback="127.0.0.1")
    port = ini.getint("server", "port", fallback=8000)
    return host, port


def schritt(log, text: str) -> None:
    """One line with the time, written at once - so an empty log can
    no longer hide where a start got stuck (O-93: hung at boot, log
    empty)."""
    log.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {text}\n")
    log.flush()


def main() -> None:
    basis = ordner()
    basis.mkdir(parents=True, exist_ok=True)
    # pythonw has no console: everything the app and the server say goes
    # into the log file. Kept small - a new file with every start.
    log = open(basis / "filament.log", "w", encoding="utf-8", buffering=1)  # noqa: SIM115
    sys.stdout = sys.stderr = log
    schritt(log, f"Start (Python {sys.version.split()[0]}, Programm {PROGRAMM})")
    # Should the start hang anyway: after three minutes Python writes
    # where each thread stands into this file. Once, and harmless when
    # the app is running fine by then.
    schritt(log, "Nach 3 Minuten folgt einmal ein Abbild der Threads zur Fehlersuche – kein Fehler.")
    faulthandler.dump_traceback_later(180, repeat=False, file=log)
    os.environ["FILAMENT_DATA_DIR"] = str(basis / "data")
    os.chdir(PROGRAMM)
    sys.path.insert(0, str(PROGRAMM))
    host, port = einstellungen(basis)
    schritt(log, f"Einstellungen gelesen: {host}:{port}")

    import uvicorn

    schritt(log, "Server wird gestartet")
    uvicorn.run("app.main:app", host=host, port=port, use_colors=False)


if __name__ == "__main__":
    main()
