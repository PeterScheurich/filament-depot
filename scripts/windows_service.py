"""Filament Depot as a Windows service (native way without
Docker/WSL, E-53).

Prerequisite: `pip install -r requirements.txt` in a venv under `.venv`
in the project folder (see README, section "Installation unter Windows
ohne Docker"). The app runs permanently as a background service, even
without a user session being logged in.

Commands (in a PowerShell/command prompt **as administrator**, in the
project folder):

    .venv\\Scripts\\python scripts\\windows_service.py install
    .venv\\Scripts\\python scripts\\windows_service.py start
    .venv\\Scripts\\python scripts\\windows_service.py stop
    .venv\\Scripts\\python scripts\\windows_service.py remove
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import servicemanager
import win32event
import win32service
import win32serviceutil

PROJECT_DIR = Path(__file__).resolve().parent.parent
PYTHON_EXE = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"


class FilamentDepotService(win32serviceutil.ServiceFramework):
    _svc_name_ = "FilamentDepot"
    _svc_display_name_ = "Filament Depot"
    _svc_description_ = (
        "Selbst gehostete Bestandsverwaltung für 3D-Druck-Filament "
        "(FastAPI, läuft lokal auf Port 8000)."
    )

    def __init__(self, args: list[str]) -> None:
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.process: subprocess.Popen | None = None

    def SvcStop(self) -> None:
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        if self.process is not None:
            self.process.terminate()
        win32event.SetEvent(self.stop_event)

    def SvcDoRun(self) -> None:
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, ""),
        )
        env = os.environ.copy()
        env.setdefault("FILAMENT_DATA_DIR", str(PROJECT_DIR / "data"))
        self.process = subprocess.Popen(
            [
                str(PYTHON_EXE),
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "0.0.0.0",
                "--port",
                "8000",
            ],
            cwd=str(PROJECT_DIR),
            env=env,
        )
        win32event.WaitForSingleObject(self.stop_event, win32event.INFINITE)


if __name__ == "__main__":
    win32serviceutil.HandleCommandLine(FilamentDepotService)
