# Änderungen

Was sich von Version zu Version ändert. Die neueste steht oben.
Fehler und Wünsche bitte auf der GitHub-Seite des Projekts unter
„Issues“ melden.

*English version: `CHANGELOG.md`*

## 0.10.0 – erste Beta (2026-12-17)

Die erste Fassung für Testerinnen und Tester. Im Alltag gut nutzbar,
es werden aber noch Fehler auftauchen. Installation: siehe
`INSTALLATION.de.md`.

### Was die App kann

- **Bestand über mehrere Standorte:** Sorten, Hersteller, Materialien
  und Standorte von Hand anlegen; jede Rolle einzeln erfassen, mit
  Status (verpackt, in Nutzung, verbraucht), Restmenge, Verlauf und
  Umlagern zwischen Standorten. Als Bestand zählen nur verpackte
  Rollen; geöffnete werden daneben angezeigt.
- **Mindestbestand und Nachbestellen** je Sorte und Standort.
- **Übersicht** je Standort, zusammengefasst nach Material oder Farbe.
- **Lager** als feinere Einteilung innerhalb eines Standorts
  (einschaltbar).
- **Datensicherung:** alle Daten als eine Datei herunterladen und
  wieder einspielen, auch über vorhandene Daten (mit Kopie vorher).
- **Darstellung:** hell, dunkel, hoher Kontrast und eigene Farbschemata,
  Schriftgröße, Inhaltsbreite, Startseite.
- **Sprachen:** Deutsch und Englisch; die Hilfe zusätzlich in Leichter
  Sprache.
- **Hilfe in der App** mit „Erste Schritte“.

Einzeln zuschaltbare Module:

- **NFC:** Rollen mit NFC-Stickern verbinden; Tags lesen und schreiben
  am Android-Smartphone oder mit einem USB-Leser am PC.
- **Katalog:** Sorten aus SpoolmanDB übernehmen.
- **Etikettendruck:** Etiketten mit QR-Code als CSV/Excel.
- **Inventur:** Bestand eines Standorts Rolle für Rolle abgleichen.
- **Anmeldung:** Konten mit den Rollen Admin, Standard und „Nur lesen“.
- **Mail-Posteingang:** Bestellbestätigungen per IMAP abrufen und als
  erwartete Rollen anlegen (bisher nur Bambu Lab).
- **API:** Bestand lesbar für andere Programme wie Home Assistant.

### Bekannte Grenzen

- Die **Setup-Datei ist nicht signiert** – Windows warnt beim Start
  („Weitere Informationen“ → „Trotzdem ausführen“).
- **Tags schreiben am Smartphone** geht nur mit Android und Chrome und
  nur über HTTPS. iPhones können Tags lesen, aber nicht schreiben. Der
  USB-NFC-Leser am PC funktioniert nur unter Windows.
- **Virenschutz unter Windows:** Windows Defender hat das Hilfsprogramm
  für den USB-NFC-Leser zeitweise als „Trojan:Win32/Bearfoos.B!ml“
  gemeldet und entfernt. Wir halten das für einen Fehlalarm, wie er bei
  neuen, nicht signierten Programmen vorkommt, und haben ihn Microsoft
  gemeldet; die Antwort steht noch aus. Mit aktuellen Definitionen
  (1.467.45.0, 2026-12-17) schlägt Defender bei uns nicht mehr an, die
  Meldung kann aber wiederkommen. Die App selbst und die Setup-Datei
  waren nicht betroffen. Wer keinen USB-Leser nutzt, braucht das
  Hilfsprogramm nicht.
- **Leichte Sprache** gibt es bisher nur für die Hilfe, nicht für die
  ganze Oberfläche.
- **Kein Hinweis auf neue Versionen** in der App: neue Fassungen
  erscheinen auf der GitHub-Seite unter „Releases“.
- **Docker:** Es gibt noch kein fertiges Image; es wird beim
  Installieren aus dem Quellcode gebaut. Mac und Synology sind
  ungetestet.
- **Mail-Posteingang:** Das Kennwort des Postfachs wird im Klartext
  gespeichert; erkannt werden bisher nur Bestellmails von Bambu Lab.
  Abruf nur von Hand, kein Mail-Versand.
- **Home Assistant** liest den Bestand über die API; eine eigene
  Integration gibt es nicht.
- Eine Anmeldung bleibt auf dem Gerät bestehen, bis man sich abmeldet
  oder sie 90 Tage nicht genutzt wird – auf gemeinsam genutzten PCs
  abmelden.
