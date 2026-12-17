# NFC-PC-Helfer

Eigenständiges kleines Programm für einen **USB-NFC-Leser am PC** (z. B.
ACS ACR122U) – **kein Teil der App** und nicht im Docker-Image enthalten.
Es läuft auf dem Rechner, an dem der Leser
angeschlossen ist, und wird von Filament Depot automatisch
genutzt, sobald es läuft und kein Web NFC verfügbar ist (Desktop-Browser,
iPhone) – als Ersatz für „Tag an das Smartphone halten“.

## Voraussetzungen

- Ein PC/SC-fähiger USB-NFC-Leser (getestet: ACS ACR122U). Windows
  erkennt ihn in aller Regel von selbst, ohne eigene Treiberinstallation.
- Python (3.9 oder neuer).
- Die eigenen NFC-Sticker (NTAG/Mifare Ultralight, NFC-Forum Type 2).

## Installation und Start

**Normaler Weg:** In der App unter „Einstellungen → USB-NFC-Leser am PC“
herunterladen (serviert direkt die hier liegende `nfc-pc-helfer.exe`).
Für die Entwicklung reicht auch der direkte Doppelklick auf diese Datei:
`nfc-pc-helfer.exe`
doppelklicken. Beim allerersten Start fragt ein Windows-Dialog um
Zustimmung, bevor irgendetwas eingerichtet wird – erst danach legt sich
eine Kopie in den Windows-Autostart-Ordner
(`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup`). **Wichtig,
steht auch im Zustimmungsdialog selbst:** Nach der Zustimmung läuft der
Dienst ab jedem Windows-Start automatisch im Hintergrund mit – aber
**nur**, solange beim Start (mit etwas Wartezeit, falls Windows den
USB-Leser gerade erst noch erkennt) tatsächlich ein Leser gefunden wird;
sonst beendet er sich gleich wieder. Während der Dienst läuft: gemessen
rund 25 MB Arbeitsspeicher, keine spürbare Prozessorlast im Leerlauf.
Rückgängig machen: die Datei im Autostart-Ordner einfach löschen.
Eine neuere Version ersetzt die eingerichtete von selbst (siehe
„Version“ unten). Kein
Fenster mehr sichtbar – Meldungen landen in
`%LOCALAPPDATA%\FilamentDepot\nfc-pc-helfer.log`.

**Als Python-Skript (zum Entwickeln/Testen):**

```powershell
pip install -r requirements.txt
python nfc_pc_helfer.py
```

Läuft dabei ohne Zustimmungsdialog und ohne Autostart-Eintrag – einfach
im Vordergrund, `Strg+C` zum Beenden. Auch hier gilt: ohne erkannten
Leser beendet es sich nach `WARTEZEIT_AUF_LESER_SEKUNDEN` von selbst –
zum Testen ohne angeschlossenen Leser die Umgebungsvariable
`NFC_HELFER_IMMER_LAUFEN=1` setzen.

In beiden Fällen meldet sich der Dienst auf `http://127.0.0.1:51823` und
nimmt **nur** Anfragen von der eigenen App entgegen: von jeder Adresse
dieses PCs (`localhost`, `127.0.0.1`, jeder Port) und von Adressen, die
ausdrücklich freigegeben sind – andere Webseiten im selben Browser werden
abgewiesen. Eine Adresse ist nicht fest eingebaut.

**Adresse freigeben** (die App läuft unter einem eigenen Namen, z. B.
hinter einem Reverse-Proxy): In der App unter Einstellungen → USB-NFC-
Leser am PC auf „Diese Adresse freigeben“ drücken. Der Browser öffnet
den Link `nfc-pc-helfer:freigeben/<Adresse>`, der Helfer fragt in einem
Windows-Fenster nach und merkt sich die Adresse nach „Ja“ in
`%LOCALAPPDATA%\FilamentDepot\nfc-pc-helfer-adressen.txt` (eine
Zeile je Adresse; Zeile löschen = Freigabe zurücknehmen). Eine noch nicht
freigegebene Seite erfährt von `/status` nur, dass der Helfer läuft und
welche Version er hat – nicht den Leser, und lesen oder schreiben kann
sie nicht. Für die Entwicklung lassen sich Adressen zusätzlich über die
Umgebungsvariable `NFC_HELFER_ORIGINS` (kommagetrennt) ergänzen, der
Port über `NFC_HELFER_PORT`.

**Die `.exe` neu bauen** (nach jeder Änderung an `nfc_pc_helfer.py` nötig
– der Server läuft unter Linux/Docker und kann die `.exe` nicht selbst
bauen, deshalb liegt die fertige Datei mit im Repository):

```powershell
python nfc-pc-helfer\bauen.py
```

Das Skript baut in einer eigenen Umgebung (`build\umgebung`) nur mit
den Bibliotheken des Helfers, prüft, dass die Leser-Bibliothek in der
`.exe` steckt, und legt sie hier als `nfc-pc-helfer.exe` ab. Die `.exe`
bringt Python und alles Nötige mit und läuft auf jedem Windows-PC, auch
ohne installierte App. Die `nfc-pc-helfer.exe` danach committen – sonst bleibt der
Download in den Einstellungen auf dem alten Stand, was die Rollenseite
über den Versionshinweis zumindest bemerkbar macht.

## Funktionsweise

Die Rollenseite (`/rollen/<id>`) prüft beim Laden zuerst, ob Web NFC
verfügbar ist (Smartphone). Wenn nicht, versucht sie kurz, diesen Dienst
unter `http://127.0.0.1:51823/status` zu erreichen. Antwortet er, wird der
„Tag schreiben“-Knopf aktiviert und nutzt ab dann denselben Ablauf wie
Web NFC (erst lesen, Konfliktprüfung über den normalen Server, dann
schreiben) – nur die eigentliche NFC-Ein-/Ausgabe läuft über diesen
lokalen Dienst statt über das Smartphone.

Ab Version 5 kann der Dienst einen Tag auch leeren (`/leeren`), für
„Tag leeren und lösen“ auf der Rollenseite. Eine ältere Version meldet
dort einen Fehler; dann wie unten beschrieben aktualisieren.

## Version

`HELFER_VERSION` in `nfc_pc_helfer.py` – Rollen- und Inventurseite
vergleichen das mit `ERWARTETE_HELFER_VERSION` in
`app/static/nfc_leser.js` und zeigen nur einen
Hinweis bei Abweichung (nutzen den Dienst trotzdem weiter). Bei jeder
inhaltlichen Änderung hier hochzählen und dort nachziehen, dann die
`.exe` neu bauen.

**Aktualisieren (ab Version 4):** Die neue Datei herunterladen und
öffnen. Findet sie im Autostart eine ältere Kopie, fragt sie einmal nach,
beendet die alte, ersetzt sie (gleicher Name und Ort, Autostart und
`nfc-pc-helfer:`-Adresse bleiben gültig) und startet die neue von dort.
Die heruntergeladene Datei kann danach gelöscht werden. Welche Version
eingerichtet ist, steht in
`%LOCALAPPDATA%\FilamentDepot\nfc-pc-helfer-version.txt`; fehlt die
Datei, gilt die Kopie als Version 3 oder älter.

## Grenzen (Stand jetzt)

- Nur für NTAG/Mifare-Ultralight-kompatible Tags getestet (unsere
  eigenen Sticker), nicht allgemein für beliebige NFC-Chips.
- Nur für Windows gebaut/getestet (Autostart-Ordner, `MessageBoxW`).
- Kein Weg, von der App aus zu erkennen, ob ein NFC-Leser angeschlossen
  ist, **bevor** dieses Programm installiert/gestartet wurde – das
  bräuchte WebUSB, das für diese Geräteklasse unter Windows am
  CCID-Treiber scheitert.
- Ein erst **während** einer laufenden Sitzung angeschlossener Leser
  "weckt" einen schon beendeten Dienst nicht auf – nur beim (erneuten)
  Start wird geprüft.
