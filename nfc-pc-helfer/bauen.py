"""Builds nfc-pc-helfer.exe - always the same way, so it cannot go wrong.

    python nfc-pc-helfer\\bauen.py

The .exe must run on any Windows PC, also one without the app and without
Python. PyInstaller packs only what the Python it runs in has installed -
built from the app's environment, the reader library (pyscard) was missing
and the .exe stopped at start with "No module named 'smartcard'"
(2026-12-14). So this script:

1. creates a separate environment in build\\umgebung (not committed) with
   only requirements.txt and PyInstaller;
2. builds the single-file .exe from nfc_pc_helfer.py;
3. checks that the reader library is inside - otherwise it stops;
4. copies the result to nfc-pc-helfer.exe next to this script (commit it).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import venv
from pathlib import Path

HIER = Path(__file__).resolve().parent
BAU = HIER / "build"
UMGEBUNG = BAU / "umgebung"
PYTHON = UMGEBUNG / "Scripts" / "python.exe"


def ausfuehren(*befehl: str) -> str:
    return subprocess.run(befehl, check=True, capture_output=True, text=True).stdout


def main() -> int:
    if sys.platform != "win32":
        print("The .exe can only be built on Windows.", file=sys.stderr)
        return 2
    if not PYTHON.exists():
        print("Creating the build environment ...")
        venv.create(UMGEBUNG, with_pip=True)
    ausfuehren(str(PYTHON), "-m", "pip", "install", "-q", "-r", str(HIER / "requirements.txt"), "pyinstaller")

    print("Building ...")
    ausfuehren(
        str(PYTHON), "-m", "PyInstaller", "--onefile", "--noconsole", "--noconfirm",
        "--name", "nfc-pc-helfer",
        "--distpath", str(BAU / "dist"), "--workpath", str(BAU / "arbeit"), "--specpath", str(BAU),
        str(HIER / "nfc_pc_helfer.py"),
    )
    exe = BAU / "dist" / "nfc-pc-helfer.exe"

    # The reader library has a compiled part; if it is listed, pyscard is in.
    inhalt = ausfuehren(str(UMGEBUNG / "Scripts" / "pyi-archive_viewer.exe"), "-l", str(exe))
    if "_scard" not in inhalt:
        print("STOP - the reader library (pyscard) is missing in the .exe.", file=sys.stderr)
        return 1

    shutil.copy2(exe, HIER / "nfc-pc-helfer.exe")
    print(f"Done: {HIER / 'nfc-pc-helfer.exe'} ({exe.stat().st_size / 1e6:.1f} MB), reader library included.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
