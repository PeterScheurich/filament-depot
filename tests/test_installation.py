"""Installation and update (E-269): the version of the app, what happens
when another version meets existing data, and the start program of the
Windows installer. The installer itself needs administrator rights and
is tried out by hand; installer/build.py starts the package before it
turns it into an installer."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest
from seiten import HTML

from app.core.versionswechsel import versionswechsel_pruefen
from app.version import VERSION

PROJEKT = Path(__file__).resolve().parent.parent


def test_version_steht_an_einer_stelle_und_auf_der_einstellungen_seite(neue_installation):
    assert re.fullmatch(r"\d+\.\d+\.\d+", VERSION)
    client = neue_installation()
    assert f'<p class="hint" id="app-version">Filament Depot, Version {VERSION}</p>' in client.get(
        "/einstellungen", headers=HTML
    ).text
    englisch = client.get("/einstellungen", headers={**HTML, "cookie": "sprache=en"}).text
    assert f"Filament Depot, version {VERSION}" in englisch


def test_update_sichert_die_datenbank_und_aeltere_programme_oeffnen_keine_neueren_daten(tmp_path):
    datenbank = tmp_path / "filament.db"
    merker = tmp_path / "version.txt"

    # A fresh installation: nothing to copy, the version is noted.
    assert versionswechsel_pruefen(tmp_path, datenbank, "0.9.0") is None
    assert merker.read_text(encoding="utf-8").strip() == "0.9.0"

    # The same version again: nothing happens.
    datenbank.write_bytes(b"stand 0.9.0")
    assert versionswechsel_pruefen(tmp_path, datenbank, "0.9.0") is None
    assert not (tmp_path / "sicherungen").exists()

    # An update: the database is copied before anything touches it.
    sicherung = versionswechsel_pruefen(tmp_path, datenbank, "0.9.1")
    assert sicherung is not None and sicherung.parent == tmp_path / "sicherungen"
    assert re.fullmatch(r"filament-vor-0\.9\.1-\d{8}-\d{6}\.db", sicherung.name)
    assert sicherung.read_bytes() == b"stand 0.9.0" and merker.read_text(encoding="utf-8").strip() == "0.9.1"

    # 0.9.10 is newer than 0.9.9 - numbers, not letters.
    assert versionswechsel_pruefen(tmp_path, datenbank, "0.9.10") is not None

    # An older program does not open newer data, and says why.
    with pytest.raises(RuntimeError) as fehler:
        versionswechsel_pruefen(tmp_path, datenbank, "0.9.9")
    assert "Version 0.9.10" in str(fehler.value) and "neuere Version installieren" in str(fehler.value)
    assert merker.read_text(encoding="utf-8").strip() == "0.9.10"  # nothing changed

    # Data from before there were version numbers count as older.
    merker.unlink()
    assert versionswechsel_pruefen(tmp_path, datenbank, "0.9.0") is not None


def test_startprogramm_liest_adresse_und_port_der_installation(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("filament_start", PROJEKT / "installer" / "filament_start.py")
    start = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(start)

    # Without a file: this PC only - the careful choice.
    assert start.einstellungen(tmp_path) == ("127.0.0.1", 8000)
    (tmp_path / "einstellungen.ini").write_text("[server]\nhost=0.0.0.0\nport=8010\n", encoding="utf-8")
    assert start.einstellungen(tmp_path) == ("0.0.0.0", 8010)

    monkeypatch.setenv("FILAMENT_INSTALL_DIR", str(tmp_path))
    assert start.ordner() == tmp_path
    monkeypatch.delenv("FILAMENT_INSTALL_DIR")
    monkeypatch.setenv("PROGRAMDATA", r"C:\ProgramData")
    assert start.ordner() == Path(r"C:\ProgramData") / "Filament Depot"


def test_installer_und_einrichtung_meinen_dasselbe():
    """The installer, the set-up script and the start program name the
    same task, folder and files - a typo here only shows on a user's PC."""
    iss = (PROJEKT / "installer" / "filament-depot.iss").read_text(encoding="utf-8")
    ps1 = (PROJEKT / "installer" / "aufgabe.ps1").read_text(encoding="utf-8")
    start = (PROJEKT / "installer" / "filament_start.py").read_text(encoding="utf-8")
    bau = (PROJEKT / "installer" / "build.py").read_text(encoding="utf-8")
    assert ps1.isascii()  # Windows PowerShell reads a file without a mark as ANSI
    assert '$Name = "Filament Depot"' in ps1 and "filament_start.py" in ps1 and r"python\pythonw.exe" in ps1
    for aktion in ("einrichten", "starten", "stoppen", "entfernen"):
        assert f"-Aktion {aktion}" in iss and f'"{aktion}"' in ps1, aktion
    # PowerShell does not tell upper from lower case: no variable may be
    # named like a parameter (the first install created no task for that).
    parameter = {name.lower() for name in re.findall(r"\]\$(\w+)", ps1.split(")\n\n$ErrorActionPreference")[0])}
    zugewiesen = {name.lower() for name in re.findall(r"^\s*\$(\w+)\s*=", ps1, flags=re.M)}
    assert parameter >= {"aktion", "port", "heimnetz", "probe"} and not (parameter & zugewiesen), parameter & zugewiesen
    assert r"{commonappdata}\Filament Depot\einstellungen.ini" in iss
    assert '"Filament Depot"' in start and '"einstellungen.ini"' in start
    for datei in ("filament_start.py", "aufgabe.ps1"):
        assert f'"{datei}"' in bau, datei
    # the installer waits until the app answers before it opens the browser
    assert "-Aktion starten -Port " in iss and "/healthz" in ps1
    # an update keeps address and port, and never deletes the data folder
    assert "GetIniString('server'" in iss and "{commonappdata}" not in iss.split("[UninstallDelete]")[1].split("[Code]")[0]
