> English: [README.md](README.md)

# Filament Depot

Selbst hostbare Bestandsverwaltung für 3D-Druck-Filament über mehrere
Standorte. Das Basisprodukt ist vollständig von Hand bedienbar; optionale
Module ergänzen z. B. NFC-Sticker, Filament-Katalog, Home Assistant und
Etiketten-Export.

**Installieren und nutzen:** [INSTALLATION.de.md](INSTALLATION.de.md) –
Windows-Installer, Docker, Update, Heimnetz, HTTPS. Diese README
richtet sich an alle, die am Code arbeiten.

**Stand:** Erste Beta (0.10.0), in Entwicklung. Was sie kann und wo
ihre Grenzen liegen – auch Warnungen von Windows bei der Installation –
steht in [CHANGELOG.de.md](CHANGELOG.de.md). Die Lagerverwaltung selbst ist voll nutzbar;
die Module NFC, Katalog, Etiketten-Export, Anmeldung und Mail-Posteingang
sind gebaut, Home Assistant kann den Bestand über die API lesen. Für
Windows gibt es einen Installer (Testfassung, siehe unten).

- Anforderungen: `docs/anforderungen.md`
- Datenmodell: `docs/datenmodell.md`
- Oberfläche (UI/UX): `docs/oberflaeche.md`
- Begriffsliste Deutsch–Englisch: `docs/begriffsliste.md`
- Englische Übersetzungen von Anforderungen, Datenmodell und Oberfläche: `docs/en/`

Kommentare im Code verweisen mit Nummern wie E-123 (Entscheidung) oder
O-45 (offener Punkt) auf das Arbeitsprotokoll des Projekts; es wird nicht
veröffentlicht.

Lizenz: GNU AGPL-3.0, siehe `LICENSE`.

## Entwicklung (lokal)

```
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python -m uvicorn app.main:app --reload
```

Die SQLite-Datei entsteht dabei unter `./data/filament.db`.

### Wegwerf-Instanz für Seiten mit Anmeldung

Die Entwicklungs-Instanz läuft ohne Anmeldung. Um Seiten anzusehen, die
eine brauchen (Benutzer, Sitzungen, Anmelden), gibt es in
`.claude/launch.json` die zweite Konfiguration `filament-wegwerf`: Port
8001, eigener Datenordner `data-wegwerf/` (nicht im Repository). Der
Ordner darf jederzeit gelöscht werden; die Instanz beginnt dann leer.

### Tests und Seitenprüfung (E-213)

```
.venv/Scripts/pip install -r requirements-dev.txt
.venv/Scripts/python -m pytest
```

Läuft vor jedem Commit, dauert knapp eine Minute und arbeitet nur auf
Wegwerf-Installationen in einem temporären Ordner – `./data` wird nie
angefasst, es gibt keinen Zugriff aufs Internet.

- `tests/test_kernablaeufe.py` – die Kernabläufe: Erfassen, Bestand zählen,
  Sicherung und Rückspielen, Fehlerseiten, Anmeldung, Module aus.
- `tests/test_module.py` – je Modul: ausgeschaltet heißt, jede seiner
  Seiten ist gesperrt, Menüpunkt und Kachel sind weg, der Rest läuft.
- `tests/test_nfc_etiketten.py`, `tests/test_konnektoren.py`,
  `tests/test_mail_posteingang.py`, `tests/test_katalog.py`,
  `tests/test_anmeldung.py` – die Abläufe der einzelnen Module.
- `tests/test_quelltext.py` – prüft den Quelltext der App auf Namen, die
  es nicht gibt oder die sich gegenseitig verdecken.
- `tests/test_sprache.py` – Sprachdateien vollständig und stimmig, kein
  fester Text in umgestellten Vorlagen; `tests/noch_feste_texte.json`
  führt, was noch umzustellen ist, und darf nur kürzer werden.
- `tests/test_seitenpruefung.py` – öffnet jede Seite in einem echten Browser
  (Edge muss installiert sein) und misst Kontrast in allen Kombinationen
  aus App- und Systemdesign, Beschriftungen, Überschriften, Trefferflächen,
  Seitenbreite am Smartphone, Skriptfehler und Abrufe ins Internet.
- `tests/bekannte_abweichungen.json` – was die Seitenprüfung bei ihrer
  Einführung schon vorfand. Neue Abweichungen lassen den Test scheitern;
  behobene auch, bis die Liste mit `--ausgangsstand-schreiben` neu
  geschrieben ist. Die Liste darf nur kürzer werden.
- `tests/seiten.py` – Verzeichnis aller Seiten. Eine neue Seite muss dort
  eingetragen werden, sonst scheitert ein Test.

## Mit Docker

```
docker compose up --build
```

Läuft dann unter http://localhost:8000, Daten liegen in `./data`.
Docker Desktop nutzt unter Windows selbst WSL2 im Hintergrund – wer
das vermeiden möchte, nutzt den folgenden Weg (E-53).

### Umgebungs-Kennzeichnung (E-135)

Läuft neben der eigentlichen Installation noch eine Test-/Entwicklungs-
Instanz, zeigt die Umgebungsvariable `FILAMENT_ENV_LABEL` eine auffällige
Kennzeichnung oben neben dem Titel an (z. B. „Entwicklung“ oder „Test“) –
ohne sie unverändertes Verhalten, kein Hinweis.

```
docker compose run -e FILAMENT_ENV_LABEL=Entwicklung ...
```

oder in `docker-compose.yml`/`docker-compose.override.yml` unter
`environment:` eingetragen.

### Zeitzone (E-284)

Uhrzeiten zeigt die App in der Zeitzone des Servers. Das Docker-Image
ist mit `TZ=Europe/Berlin` vorbelegt; eine andere Zone ebenso unter
`environment:` eintragen (z. B. `TZ=Europe/Vienna`). Unter Windows gilt
die Uhrzeit des Rechners.

## Windows-Installer (Testfassung, E-269)

Eine Datei, die alles enthält – die App, ein eigenes Python und die
Bibliotheken. Doppelklick, Windows-Rückfrage bestätigen, wählen ob nur
dieser PC oder auch das Heimnetz, fertig. Die App startet danach mit
Windows und läuft im Hintergrund.

- Programm: `C:\Program Files\Filament Depot`
- Daten, Einstellungen, Protokoll: `C:\ProgramData\Filament Depot`
  (bleibt bei Update und Deinstallation erhalten)
- Update: die neuere Setup-Datei ausführen. Vorher legt die App eine
  Kopie der Datenbank unter `data\sicherungen\` an.

Was die Wahl „Auch andere Geräte im Heimnetz“ bedeutet, erklärt
[INSTALLATION.de.md](INSTALLATION.de.md) für Nutzende.

Bauen (braucht [Inno Setup 6](https://jrsoftware.org/isinfo.php)):

```
.venv\Scripts\python installer\build.py
```

Das Ergebnis liegt unter `installer\dist\`. Die Versionsnummer steht in
`app/version.py`. Die Datei ist nicht signiert; Windows warnt beim Start.

## Installation unter Windows ohne Docker (E-53)

Läuft rein nativ, ganz ohne Docker oder WSL2. Voraussetzung: Python
3.12 oder neuer (von [python.org](https://www.python.org/downloads/)).

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

Kurz ausprobieren (im Vordergrund, zum Beenden Strg+C):

```
.venv\Scripts\python -m uvicorn app.main:app
```

**Als Windows-Dienst einrichten** (läuft dauerhaft im Hintergrund,
auch ohne angemeldete Benutzersitzung) – PowerShell/Eingabeaufforderung
**als Administrator**, im Projektordner:

```
.venv\Scripts\python scripts\windows_service.py install
.venv\Scripts\python scripts\windows_service.py start
```

Beenden bzw. entfernen:

```
.venv\Scripts\python scripts\windows_service.py stop
.venv\Scripts\python scripts\windows_service.py remove
```

Die SQLite-Datei entsteht unter `./data/filament.db`. Für HTTPS von
außen weiterhin ein Reverse-Proxy davor (E-25).

## Reverse-Proxy

Was der Proxy an die App weiterreichen muss, steht in
[INSTALLATION.de.md](INSTALLATION.de.md), Abschnitt „HTTPS“.
