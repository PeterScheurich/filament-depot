"""Builds the Windows installer of the Filament Depot (E-269).

    .venv\\Scripts\\python installer\\build.py

What it does, all inside installer/build/ (not part of the repository):
1. fetches the embeddable Python from python.org (once; kept in build/cache),
2. unpacks it to build/bundle/python and lets it find the app and its libraries,
3. installs the libraries of requirements.txt into it (pywin32 is left out:
   the installed app runs as a scheduled task, not as a service),
4. copies the app, the USB NFC helper and the start program next to it,
5. starts the package once and asks it for /healthz, and runs the set-up
   script as a trial - a package that does not start is not turned into
   an installer,
6. has Inno Setup compile installer/dist/Filament-Depot-<version>-Setup.exe.

Needs Inno Setup 6 (https://jrsoftware.org/isinfo.php); `--ohne-setup`
stops after step 5.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
PROJEKT = HIER.parent
BAU = HIER / "build"
BUNDLE = BAU / "bundle"
sys.path.insert(0, str(PROJEKT))
from app.version import VERSION  # noqa: E402

# The same Python the app is developed and tested with.
PYTHON = "{}.{}.{}".format(*sys.version_info[:3])
PYTHON_ZIP = f"python-{PYTHON}-embed-amd64.zip"
PYTHON_URL = f"https://www.python.org/ftp/python/{PYTHON}/{PYTHON_ZIP}"
ISCC = [
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
    Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
    Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
]


def python_holen() -> Path:
    ziel = BAU / "cache" / PYTHON_ZIP
    if not ziel.is_file():
        ziel.parent.mkdir(parents=True, exist_ok=True)
        print("hole", PYTHON_URL)
        urllib.request.urlretrieve(PYTHON_URL, ziel)  # noqa: S310 - fixed address of python.org
    return ziel


def bundle_bauen() -> None:
    if BUNDLE.exists():
        shutil.rmtree(BUNDLE)
    python = BUNDLE / "python"
    with zipfile.ZipFile(python_holen()) as archiv:
        archiv.extractall(python)
    # The embeddable Python only looks where this file says: its own
    # library, the installed libraries, and the folder above (the app).
    pth = next(python.glob("python*._pth"))
    stamm = pth.stem  # python314
    pth.write_text(f"{stamm}.zip\n.\nLib\\site-packages\n..\n", encoding="ascii")

    anforderungen = [
        zeile for zeile in (PROJEKT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if zeile.strip() and not zeile.startswith("pywin32")
    ]
    liste = BAU / "requirements-bundle.txt"
    liste.write_text("\n".join(anforderungen) + "\n", encoding="utf-8")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--quiet", "--no-compile", "--only-binary=:all:",
         "--target", str(python / "Lib" / "site-packages"), "-r", str(liste)],
        check=True,
    )
    muster = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(PROJEKT / "app", BUNDLE / "app", ignore=muster)
    shutil.copytree(PROJEKT / "nfc-pc-helfer", BUNDLE / "nfc-pc-helfer",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "build", "dist", "*.spec", "*.log"))
    for name in ("filament_start.py", "aufgabe.ps1"):
        shutil.copy2(HIER / name, BUNDLE / name)
    shutil.copy2(PROJEKT / "LICENSE", BUNDLE / "LICENSE")


def bundle_pruefen(port: int = 8765) -> None:
    """Start the package the way the scheduled task does, with a folder
    of its own instead of %PROGRAMDATA%, and ask it whether it is there."""
    with tempfile.TemporaryDirectory() as ordner:
        Path(ordner, "einstellungen.ini").write_text(f"[server]\nhost=127.0.0.1\nport={port}\n", encoding="utf-8")
        umgebung = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "VIRTUAL_ENV"))}
        umgebung["FILAMENT_INSTALL_DIR"] = ordner
        prozess = subprocess.Popen([str(BUNDLE / "python" / "pythonw.exe"), str(BUNDLE / "filament_start.py")],
                                   cwd=BUNDLE, env=umgebung)
        try:
            for _ in range(60):
                time.sleep(0.5)
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=2) as antwort:  # noqa: S310
                        if antwort.status == 200:
                            seite = urllib.request.urlopen(f"http://127.0.0.1:{port}/einstellungen", timeout=5).read().decode()  # noqa: S310
                            assert f"Version {VERSION}" in seite, "settings page does not show the version"
                            assert Path(ordner, "data", "filament.db").is_file(), "database not in the data folder"
                            print("Paket startet und antwortet, Version", VERSION)
                            return
                except OSError:
                    if prozess.poll() is not None:
                        break
            raise SystemExit("Paket startet nicht:\n" + Path(ordner, "filament.log").read_text(encoding="utf-8")[-3000:])
        finally:
            prozess.terminate()
            prozess.wait(timeout=10)


def einrichtung_pruefen() -> None:
    """Run the set-up script as far as it goes without administrator
    rights: everything except registering the task. Its first version
    failed on the very first line of that part."""
    ergebnis = subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(BUNDLE / "aufgabe.ps1"),
         "-Aktion", "einrichten", "-Port", "8010", "-Heimnetz", "-Probe"],
        capture_output=True, text=True,
    )
    if ergebnis.returncode != 0 or "Probe:" not in ergebnis.stdout:
        raise SystemExit("Einrichtungs-Skript scheitert:\n" + ergebnis.stdout + ergebnis.stderr)
    print("Einrichtungs-Skript: Probe bestanden")


def setup_bauen() -> Path:
    iscc = next((pfad for pfad in ISCC if pfad.is_file()), None)
    if iscc is None:
        raise SystemExit("Inno Setup 6 nicht gefunden (ISCC.exe) - https://jrsoftware.org/isinfo.php")
    subprocess.run([str(iscc), "/Q", f"/DAppVersion={VERSION}", f"/DQuelle={BUNDLE}", str(HIER / "filament-depot.iss")],
                   check=True, cwd=HIER)
    return HIER / "dist" / f"Filament-Depot-{VERSION}-Setup.exe"


if __name__ == "__main__":
    bundle_bauen()
    bundle_pruefen()
    einrichtung_pruefen()
    if "--ohne-setup" not in sys.argv:
        datei = setup_bauen()
        print(f"{datei}  ({datei.stat().st_size / 1_000_000:.1f} MB)")
