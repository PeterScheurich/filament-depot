"""Shared set-up for all tests.

Every test works on a throwaway installation: an empty database in a
temporary folder. Nothing here ever touches ./data, the development
instance or the test VM, and nothing reaches the internet.
"""

from __future__ import annotations

import contextlib

import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

PROJEKT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJEKT))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def pytest_addoption(parser):
    parser.addoption(
        "--ausgangsstand-schreiben",
        action="store_true",
        help="Seitenprüfung: die Liste der bekannten Abweichungen neu schreiben, statt gegen sie zu prüfen.",
    )


def app_laden(datenordner: Path):
    """Import the app freshly against the given data folder.

    The app reads its data folder once, at import. So all `app` modules are
    dropped and imported again. Consequence: only ONE such app may be in use
    at a time within a test - an app created earlier must not be used any
    more after this call (parts of it would look into the new database)."""
    os.environ["FILAMENT_DATA_DIR"] = str(datenordner)
    os.environ.pop("FILAMENT_ENV_LABEL", None)
    for name in [n for n in sys.modules if n == "app" or n.startswith("app.")]:
        del sys.modules[name]
    from app.main import app

    return app


@pytest.fixture(autouse=True)
def kein_internet(monkeypatch):
    """No test may fetch anything from the internet (catalogue, Wikipedia)."""

    def gesperrt(*args, **kwargs):
        raise urllib.error.URLError("Tests laufen ohne Internet")

    monkeypatch.setattr(urllib.request, "urlopen", gesperrt)


@pytest.fixture
def neue_installation(tmp_path_factory):
    """Returns a function that creates a fresh, empty installation and
    hands back a client for it (redirects are not followed, so tests can
    check where a form leads). See app_laden: one at a time."""
    from fastapi.testclient import TestClient

    offene = []

    def erzeugen() -> TestClient:
        client = TestClient(app_laden(tmp_path_factory.mktemp("daten")), follow_redirects=False)
        client.__enter__()  # runs the start-up of the app (creates tables)
        offene.append(client)
        return client

    yield erzeugen
    for client in offene:
        client.__exit__(None, None, None)


def _freier_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def _server(datenordner: Path):
    """A real server on a fresh installation in `datenordner`. Runs as its
    own process, so it is fully separate from the tests. Yields its address."""
    port = _freier_port()
    umgebung = dict(os.environ, FILAMENT_DATA_DIR=str(datenordner))
    umgebung.pop("FILAMENT_ENV_LABEL", None)
    prozess = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=PROJEKT,
        env=umgebung,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    adresse = f"http://127.0.0.1:{port}"
    try:
        import httpx

        for _ in range(100):
            try:
                if httpx.get(adresse + "/healthz", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Die Test-Installation ist nicht gestartet.")
        yield adresse
    finally:
        prozess.terminate()
        try:
            prozess.wait(timeout=10)
        except subprocess.TimeoutExpired:
            prozess.kill()


@pytest.fixture(scope="session")
def laufende_app(tmp_path_factory):
    """The server of the browser check of all pages (test_seitenpruefung):
    one for the whole run. That test changes it as it goes (login on, a
    module off) - a test that needs a known state takes `frische_app`."""
    with _server(tmp_path_factory.mktemp("browser-daten")) as adresse:
        yield adresse


@pytest.fixture
def frische_app(tmp_path_factory):
    """A server of its own for one test that operates the app in a browser
    (test_bedienung): fresh installation, nothing left over from others."""
    with _server(tmp_path_factory.mktemp("bedienung-daten")) as adresse:
        yield adresse


@pytest.fixture(scope="session")
def browser():
    """A real browser (Edge). Without Playwright or Edge the tests that
    need it are skipped - and say so, so a green run is not mistaken for
    a checked one."""
    playwright_api = pytest.importorskip(
        "playwright.sync_api", reason="Playwright fehlt: pip install -r requirements-dev.txt"
    )
    with playwright_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="msedge", headless=True)
        except Exception as fehler:  # noqa: BLE001
            pytest.skip(f"Edge lässt sich nicht starten – Browser-Tests NICHT gelaufen: {fehler}")
        yield browser
        browser.close()
