# Filament Depot installieren

Diese Anleitung ist für alle, die die App einfach nutzen wollen – ohne
Programmierkenntnisse. Wer am Code arbeiten will, findet das in der
`README.de.md`.

*English version: `INSTALLATION.md`*

## Welcher Weg passt zu dir?

| Du hast … | Weg | Stand |
|---|---|---|
| einen Windows-PC (Windows 10 oder 11, 64 Bit) | [Windows-Installer](#windows) | unterstützt |
| Linux, einen Raspberry Pi oder ein NAS mit Docker | [Docker](#linux-raspberry-pi-und-nas-mit-docker) | unterstützt |
| einen Mac, ein Synology-NAS oder anderes | [Docker](#linux-raspberry-pi-und-nas-mit-docker) | läuft voraussichtlich, ungetestet |

Die App läuft auf **einem** Gerät. Alle anderen Geräte – PC, Tablet,
Smartphone – öffnen sie einfach im Browser. Es wird nichts aus dem
Internet geladen und nichts dorthin geschickt.

Stell dir vorher eine Frage: **Willst du die App nur an diesem einen PC
nutzen, oder auch vom Smartphone aus**, etwa am Filament-Regal? Für das
Smartphone muss das Gerät, auf dem die App läuft, eingeschaltet sein,
wenn du sie nutzen willst – ein PC, der meistens läuft, oder ein NAS
bzw. Raspberry Pi eignen sich dafür am besten.

---

## Windows

### Installieren

1. Die Datei `Filament-Depot-<Version>-Setup.exe` herunterladen
   (auf der GitHub-Seite des Projekts unter „Releases“).
2. Doppelklicken. **Windows warnt** vermutlich mit „Der Computer wurde
   durch Windows geschützt“. Das liegt daran, dass die Datei nicht
   kostenpflichtig signiert ist, nicht an einem Fund. Auf **„Weitere
   Informationen“** klicken, dann auf **„Trotzdem ausführen“**.
3. Die Frage nach Administratorrechten mit „Ja“ bestätigen. Die App
   richtet sich als Hintergrunddienst ein und braucht diese Rechte dafür
   einmalig.
4. Wählen, **wer die App nutzen soll**:
   - **„Nur an diesem PC“** – die App öffnet sich nur im Browser dieses
     Rechners.
   - **„Auch andere Geräte im Heimnetz“** – auch Smartphone, Tablet und
     andere PCs zu Hause kommen hin. Was das genau heißt, steht
     [weiter unten](#auch-andere-geräte-im-heimnetz--was-heißt-das).
5. Den **Port** nur ändern, wenn 8000 bei dir schon belegt ist. Wenn du
   es nicht weißt: so lassen.
6. Fertig. Der Browser öffnet die App. Im Startmenü steht danach
   „Filament Depot öffnen“ – damit kommst du jederzeit wieder hin.

Beim ersten Öffnen führt die App dich mit **„Erste Schritte“** durch
das Anlegen von Standort, Sorte und Rolle. Die Hilfe (Fragezeichen oben)
erklärt alles Weitere.

### Was der Installer anlegt

- Das Programm unter `C:\Program Files\Filament Depot`. Es bringt
  alles mit, was es braucht – du musst nichts weiter installieren.
- Deine Daten, Einstellungen und ein Protokoll (`filament.log`) unter
  `C:\ProgramData\Filament Depot`.
- Einen Hintergrunddienst: Die App startet mit Windows, auch ohne dass
  sich jemand anmeldet. **Nach dem Einschalten dauert es etwa zwei
  Minuten**, bis sie erreichbar ist.

### Vom Smartphone oder einem anderen PC öffnen

Nur bei der Wahl „Auch andere Geräte im Heimnetz“. Du brauchst die
Adresse des PCs, auf dem die App läuft:

1. Auf diesem PC die Eingabeaufforderung öffnen (Startmenü, „cmd“
   eintippen) und `ipconfig` eingeben.
2. Bei deiner Verbindung (WLAN oder Ethernet) steht eine
   **IPv4-Adresse**, etwa `192.168.1.20`.
3. Auf dem Smartphone im Browser `http://192.168.1.20:8000` öffnen
   (deine Adresse und dein Port) und als Lesezeichen oder auf dem
   Startbildschirm speichern.

Damit die Adresse dauerhaft gleich bleibt, kannst du im Router
einstellen, dass dieser PC immer dieselbe Adresse bekommt (bei der
FRITZ!Box etwa unter „Heimnetz“ → „Netzwerk“ → Gerät bearbeiten).

### „Auch andere Geräte im Heimnetz“ – was heißt das?

Was dabei passiert, ganz konkret:

- **Es wird genau eine Tür geöffnet: die der App.** Windows lässt
  Verbindungen zu einem einzigen Anschluss (Port) zu – dem, den du im
  Installer eingetragen hast, normalerweise 8000. Deine Dateien, Ordner
  und anderen Programme werden dadurch **nicht** erreichbar.
- **Nur aus deinem eigenen Netz.** Zugelassen sind nur Geräte, die im
  selben Netz hängen wie dieser PC – zu Hause also an deinem Router,
  per Kabel oder WLAN. **Aus dem Internet kommt niemand hin**: Die
  Firewall lässt nur Geräte aus dem eigenen Netz durch, und dein Router
  leitet ohnehin nichts von außen weiter, solange du dort nicht selbst
  eine Weiterleitung einrichtest.
- **Wer hinkommt, sieht die App so wie du.** Ohne Anmeldung kann jedes
  Gerät im Netz auch Daten ändern. Das ist bei einem Haushalt, dem du
  traust, in Ordnung. Nutzen Gäste dein WLAN (nicht das Gäste-WLAN, das
  ist meist getrennt) oder sollen andere nur lesen: in der App unter
  „Einstellungen“ → „Anmeldung“ einschalten.
- **Laptop unterwegs:** Gehst du mit dem Rechner in fremde Netze (Hotel,
  Café, Bahn), sind die anderen Geräte dort „im selben Netz“ und könnten
  die App ebenfalls öffnen. Dann besser „Nur an diesem PC“ wählen oder
  die Anmeldung einschalten.
- **Umstellen geht jederzeit:** die Setup-Datei noch einmal ausführen und
  die andere Wahl treffen. Deine Daten bleiben dabei erhalten.

Für Kundige: Es ist eine eingehende Regel der Windows-Firewall namens
„Filament Depot“ – TCP, der gewählte Port, alle Netzprofile,
entfernte Adressen nur „Lokales Subnetz“. „Nur an diesem PC“ legt keine
Regel an, und die App hört dann nur auf `127.0.0.1`.

### Neue Version einspielen

Die neuere Setup-Datei herunterladen und ausführen – wie beim ersten
Mal. Deine Daten bleiben erhalten. Bevor die neue Version die Daten
anpasst, legt sie selbst eine Kopie der Datenbank an (unter
`C:\ProgramData\Filament Depot\data\sicherungen\`). Welche Version
läuft, steht in der App unter „Einstellungen“ ganz unten.

### Deinstallieren

Windows-Einstellungen → „Apps“ → „Installierte Apps“ →
„Filament Depot“ → „Deinstallieren“. Programm, Dienst und
Firewall-Regel werden entfernt. **Deine Daten bleiben** unter
`C:\ProgramData\Filament Depot` liegen, damit eine spätere
Installation sie wiederfindet. Willst du alles los sein, lösche diesen
Ordner danach von Hand.

---

## Linux, Raspberry Pi und NAS (mit Docker)

### Voraussetzungen

Docker mit „docker compose“. Auf vielen NAS heißt das „Container
Manager“ oder ähnlich; auf Linux und dem Raspberry Pi installierst du
es nach der Anleitung von Docker (docs.docker.com, „Install Docker
Engine“). Ein Raspberry Pi 4 oder neuer reicht gut.

### Installieren

1. Auf der GitHub-Seite des Projekts unter „Releases“ den Quellcode
   der neuesten Version herunterladen („Source code (zip)“ oder
   „tar.gz“) und in einen Ordner entpacken, etwa
   `~/filament-depot`.
2. In diesem Ordner ausführen:

   ```
   docker compose up -d --build
   ```

   Beim ersten Mal dauert das ein paar Minuten.
3. Im Browser `http://<Adresse des Geräts>:8000` öffnen, etwa
   `http://192.168.1.30:8000`.

Die App startet von selbst wieder, wenn das Gerät neu startet. Deine
Daten liegen im Unterordner `data` neben der `docker-compose.yml`.

**Anderer Port:** In `docker-compose.yml` die Zeile `"8000:8000"`
ändern, etwa in `"8080:8000"` (nur die erste Zahl).

**Andere Zeitzone:** Die App zeigt Uhrzeiten in deutscher Zeit
(`Europe/Berlin`). Eine andere Zone trägst du in `docker-compose.yml`
unter `environment:` ein, etwa `TZ=Europe/Vienna` – die Zeilen dafür
stehen dort schon als Kommentar.

### Neue Version einspielen

1. Den Quellcode der neuen Version herunterladen und über die alten
   Dateien entpacken. **Den Ordner `data` nicht löschen** – darin
   stehen deine Daten.
2. Wieder ausführen:

   ```
   docker compose up -d --build
   ```

Auch hier legt die App vor dem Anpassen der Daten eine Kopie der
Datenbank an (`data/sicherungen/`).

### Entfernen

`docker compose down` im Ordner der App, danach den Ordner löschen –
mit ihm auch deine Daten im Unterordner `data`.

---

## Datensicherung

Unabhängig vom Weg: In der App unter **„Einstellungen“ →
„Datensicherung“** lädst du alle Daten als eine Datei herunter. Mach
das regelmäßig und lege die Datei woanders ab als auf dem Gerät, auf
dem die App läuft. Mit derselben Seite spielst du eine Sicherung
wieder ein – auch auf einem neuen Gerät. Ist die Anmeldung
eingeschaltet, dürfen das nur Administrator-Konten.

## NFC-Tags

Die App kann Rollen mit NFC-Stickern („Tags“) verbinden. Es gibt zwei
Wege, die Tags zu beschreiben:

- **USB-NFC-Leser am PC** (getestet: ACS ACR122U): funktioniert mit
  jeder Installation, ohne weitere Einrichtung. Das kleine
  Hilfsprogramm dafür lädst du in der App unter „Einstellungen“ →
  „USB-NFC-Leser am PC“ herunter. Nur für Windows. **Hinweis:** Windows
  Defender hat das Hilfsprogramm zeitweise als Trojaner
  („Bearfoos.B!ml“) gemeldet und entfernt. Wir halten das für einen
  Fehlalarm bei einem neuen, nicht signierten Programm; er ist Microsoft
  gemeldet, eine Signatur ist geplant. Kommt die Meldung bei dir, schalte
  den Virenschutz nicht ab: Aktualisiere die Definitionen von Defender
  oder warte auf eine signierte Fassung. Alles andere in der App läuft
  ohne das Hilfsprogramm.
- **Android-Smartphone mit Chrome:** braucht eine sichere Verbindung
  (HTTPS, siehe nächster Abschnitt). iPhones können Tags lesen, aber
  nicht beschreiben – eine Grenze von Apple.

**Lesen** geht mit jedem Smartphone auch ohne HTTPS: Ein beschriebener
Tag trägt die Adresse seiner Rolle, das Smartphone öffnet sie direkt.

## HTTPS – nur für das Beschreiben von Tags am Smartphone

**Dieser Teil ist für Fortgeschrittene, und du brauchst ihn nicht**,
wenn du Tags mit dem USB-Leser am PC beschreibst.

Browser erlauben NFC nur über eine sichere Verbindung, also mit einer
Adresse, die mit `https://` beginnt. Die App selbst spricht nur
`http://`. Für HTTPS kommt ein zweites Programm davor, ein sogenannter
**Reverse-Proxy**. Er nimmt die sicheren Verbindungen an und reicht sie
an die App weiter. Dafür braucht er ein Zertifikat, und das wiederum
einen eigenen Domainnamen (etwa `filament.meine-domain.de`). Wie du zu
beidem kommst, hängt von Router, Anbieter und vorhandener Ausstattung
ab; eine Anleitung für jeden Fall gibt es hier nicht.

Läuft bei dir schon ein Reverse-Proxy (etwa auf dem NAS), trägst du die
App dort einfach ein. Ein Beispiel mit [Caddy](https://caddyserver.com),
das sich das Zertifikat selbst besorgt:

```
filament.meine-domain.de {
    reverse_proxy 192.168.1.20:8000
}
```

Der Proxy muss der App zwei Dinge mitteilen:

- **`X-Forwarded-Proto`** (`https`), damit Links in QR-Codes stimmen
  und das Anmelde-Cookie nur über HTTPS gesendet wird.
- **den Namen, unter dem die App aufgerufen wurde** – als `Host` oder
  als `X-Forwarded-Host`. Die App führt Änderungen nur aus, wenn sie
  von einer ihrer eigenen Seiten kommen. Fehlt der Name, meldet sie bei
  älteren Browsern beim Speichern „Nicht ausgeführt“.

Caddy, Traefik und Nginx Proxy Manager tun beides von sich aus. Bei
einem selbst geschriebenen nginx gehören dazu
`proxy_set_header Host $host;` und
`proxy_set_header X-Forwarded-Proto $scheme;`.

Unter Windows: Läuft der Proxy auf einem anderen Gerät, muss die App
mit „Auch andere Geräte im Heimnetz“ installiert sein.

## Wenn etwas nicht klappt

- **Die Seite öffnet sich nach dem Einschalten nicht:** etwa zwei
  Minuten warten. Die App startet erst, wenn Windows fertig
  hochgefahren ist.
- **Vom Smartphone aus nicht erreichbar:**
  - Bei der Installation „Auch andere Geräte im Heimnetz“ gewählt?
    Sonst die Setup-Datei noch einmal ausführen und umstellen.
  - Ist das Smartphone im selben WLAN – nicht im Gäste-WLAN?
  - Stimmen Adresse und Port? `http://`, nicht `https://`.
- **Die App startet nicht, weil ein anderes Programm den Port schon
  nutzt:** die Setup-Datei noch einmal ausführen, einen anderen Port
  wählen (etwa 8080) und ihn in der Adresse verwenden.
- **Sonst:** Unter Windows steht im Protokoll
  `C:\ProgramData\Filament Depot\filament.log`, was beim Start
  passiert ist. Bei Docker zeigt `docker compose logs` dasselbe.

## Fehler melden

Das hier ist eine **Beta**: Sie ist im Alltag gut nutzbar, aber es
werden noch Fehler auftauchen. Was schon bekannt ist, steht in
`CHANGELOG.de.md` unter „Bekannte Grenzen“. Wenn dir etwas auffällt, melde es bitte
auf der GitHub-Seite des Projekts unter **„Issues“**. Hilfreich sind:

- die Version (in der App unter „Einstellungen“ ganz unten),
- Windows oder Docker, und welcher Browser,
- was du getan hast, was passiert ist und was du erwartet hättest,
- bei Problemen mit dem Start: das Protokoll (siehe oben).

Mach vor dem Ausprobieren größerer Änderungen eine
[Datensicherung](#datensicherung).
