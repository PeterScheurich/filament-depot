> Deutsch: [README.de.md](README.de.md)

# Filament Depot

Self-hostable stock management for 3D printing filament across several
locations. The base product can be operated entirely by hand; optional
modules add e.g. NFC stickers, filament catalog, Home Assistant and
label export.

**Installing and using it:** [INSTALLATION.md](INSTALLATION.md) – Windows
installer, Docker, updates, home network, HTTPS. This README is for
anyone working on the code.

**Status:** First beta (0.10.0), in active development. What it can do
and its known limits – including warnings Windows shows during
installation – are in [CHANGELOG.md](CHANGELOG.md). The stock management itself is fully
usable; the modules NFC, catalog, label export, login and mail inbox are
built, and Home Assistant can read the stock through the API. For
Windows there is an installer (test version, see below).

Documentation in English (translations; the German originals are
authoritative):

- Requirements: [`docs/en/requirements.md`](docs/en/requirements.md)
- Data model: [`docs/en/data-model.md`](docs/en/data-model.md)
- User interface (UI/UX): [`docs/en/user-interface.md`](docs/en/user-interface.md)

- Glossary German–English: `docs/begriffsliste.md`

Comments in the code refer with numbers such as E-123 (decision) or O-45
(open point) to the project's working record, which is not published.

Names in the code (functions, templates, text keys, tests) are partly
German; comments are English.

License: GNU AGPL-3.0, see `LICENSE`.

## Development (local)

```
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python -m uvicorn app.main:app --reload
```

The SQLite file is created at `./data/filament.db`.

### Throwaway instance for pages with login

The development instance runs without login. To look at pages that need
one (users, sessions, sign in), `.claude/launch.json` has a second
configuration, `filament-wegwerf`: port 8001, its own data folder
`data-wegwerf/` (not in the repository). The folder may be deleted at any
time; the instance then starts empty.

### Tests and page check (E-213)

```
.venv/Scripts/pip install -r requirements-dev.txt
.venv/Scripts/python -m pytest
```

Runs before every commit, takes just under a minute and works only on
throwaway installations in a temporary folder – `./data` is never
touched, and there is no access to the internet.

- `tests/test_kernablaeufe.py` – the core flows: capturing, counting
  stock, backup and restore, error pages, login, modules off.
- `tests/test_module.py` – per module: switched off means every one of
  its pages is locked, menu entry and tile are gone, the rest runs.
- `tests/test_nfc_etiketten.py`, `tests/test_konnektoren.py`,
  `tests/test_mail_posteingang.py`, `tests/test_katalog.py`,
  `tests/test_anmeldung.py` – the flows of the individual modules.
- `tests/test_quelltext.py` – checks the source code of the app for names
  that do not exist or that hide each other.
- `tests/test_sprache.py` – language files complete and consistent, no
  fixed text in converted templates; `tests/noch_feste_texte.json`
  lists what is still to be converted and may only get shorter.
- `tests/test_seitenpruefung.py` – opens every page in a real browser
  (Edge must be installed) and measures contrast in all combinations
  of app and system design, labels, headings, target areas, page width
  on a smartphone, script errors and calls to the internet.
- `tests/bekannte_abweichungen.json` – what the page check already found
  when it was introduced. New deviations make the test fail; so do fixed
  ones, until the list is rewritten with `--ausgangsstand-schreiben`.
  The list may only get shorter.
- `tests/seiten.py` – directory of all pages. A new page must be entered
  there, otherwise a test fails.

## With Docker

```
docker compose up --build
```

Then runs at http://localhost:8000, data is kept in `./data`.
On Windows, Docker Desktop itself uses WSL2 in the background – whoever
wants to avoid that uses the following way (E-53).

### Environment marker (E-135)

If a test/development instance runs next to the actual installation,
the environment variable `FILAMENT_ENV_LABEL` shows a conspicuous marker
at the top next to the title (e.g. "Entwicklung" or "Test") – without it,
behaviour is unchanged, no marker.

```
docker compose run -e FILAMENT_ENV_LABEL=Entwicklung ...
```

or entered in `docker-compose.yml`/`docker-compose.override.yml` under
`environment:`.

### Time zone (E-284)

The app shows times in the time zone of the server. The Docker image
presets `TZ=Europe/Berlin`; enter another zone the same way under
`environment:` (e.g. `TZ=Europe/Vienna`). On Windows, the computer's
own time applies.

## Windows installer (test version, E-269)

One file that contains everything – the app, a Python of its own and the
libraries. Double-click, confirm the Windows prompt, choose whether only
this PC or the home network as well, done. Afterwards the app starts
with Windows and runs in the background.

- Program: `C:\Program Files\Filament Depot`
- Data, settings, log: `C:\ProgramData\Filament Depot`
  (kept on update and uninstall)
- Update: run the newer setup file. Before that the app copies the
  database to `data\sicherungen\`.

What the choice "Other devices in the home network as well" means is
explained for users in [INSTALLATION.md](INSTALLATION.md).

Building it (needs [Inno Setup 6](https://jrsoftware.org/isinfo.php)):

```
.venv\Scripts\python installer\build.py
```

The result is in `installer\dist\`. The version number is in
`app/version.py`. The file is not signed; Windows warns when it is run.

## Installation on Windows without Docker (E-53)

Runs purely natively, entirely without Docker or WSL2. Requirement:
Python 3.12 or newer (from [python.org](https://www.python.org/downloads/)).

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

Quick try-out (in the foreground, press Ctrl+C to stop):

```
.venv\Scripts\python -m uvicorn app.main:app
```

**Set up as a Windows service** (runs permanently in the background,
even without a logged-in user session) – PowerShell/command prompt
**as administrator**, in the project folder:

```
.venv\Scripts\python scripts\windows_service.py install
.venv\Scripts\python scripts\windows_service.py start
```

To stop or remove:

```
.venv\Scripts\python scripts\windows_service.py stop
.venv\Scripts\python scripts\windows_service.py remove
```

The SQLite file is created at `./data/filament.db`. For HTTPS from
outside, still put a reverse proxy in front (E-25).

## Reverse proxy

What the proxy has to pass on to the app is in
[INSTALLATION.md](INSTALLATION.md), section "HTTPS".
