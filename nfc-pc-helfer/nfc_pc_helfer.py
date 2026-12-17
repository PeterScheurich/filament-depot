"""Local helper program for a USB NFC reader on a PC (O-38/E-34/E-174).

Not part of the app itself (see CLAUDE.md) and does not run in the
Docker image either - a small standalone program that starts on the PC
the USB reader is plugged into (e.g. Peter's own computer, not the
server). The Filament Depot talks to it through a local web
interface, as a replacement for Web NFC on devices without a smartphone
(browser way: "Tag schreiben" on the roll page).

Accessed only through PC/SC (`pyscard`), not through `nfcpy` - this uses
the driver Windows has already loaded anyway, so there are no conflicts
over the exclusive USB access (see docs/offene-punkte.md, O-38).

Start: python nfc_pc_helfer.py   (needs: pip install pyscard)
"""

from __future__ import annotations

import ctypes
import datetime
import json
import os
import shutil
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from smartcard.System import readers

# Without a console window (--noconsole build) print() goes nowhere - and
# can even fail, because there is no real stdout. So always write to a
# log file; if a console window exists as well (e.g. when testing as
# "python nfc_pc_helfer.py"), write there too.
LOG_DATEI = Path(os.environ.get("LOCALAPPDATA", ".")) / "FilamentDepot" / "nfc-pc-helfer.log"


def _log(nachricht: str) -> None:
    zeile = f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {nachricht}"
    if sys.stdout is not None:
        try:
            print(zeile)
        except Exception:
            pass
    try:
        LOG_DATEI.parent.mkdir(parents=True, exist_ok=True)
        with LOG_DATEI.open("a", encoding="utf-8") as datei:
            datei.write(zeile + "\n")
    except Exception:
        pass

PORT = int(os.environ.get("NFC_HELFER_PORT", "51823"))

# Simple running number (no SemVer needed) - the roll page compares it
# with the version it expects itself and points to a possible update if
# they differ (feedback from Peter, 2026-11-26). Increase it with every
# change in content to this program.
# 3: /lesen also returns the address on the tag (E-279)
# 4: replaces an older copy in the Autostart folder by itself (E-289)
# 5: /leeren erases a tag (E-293)
# 6: addresses are released by the user, none built in (O-90)
HELFER_VERSION = "7"

# Only these addresses may call the service (CORS alone is not enough as
# protection: a browser runs a "simple" POST anyway, even if it discards
# the response afterwards because of CORS - so the Origin header is
# checked here on the server itself, not just mirrored).
#
# Every address on this PC is served, on any port (E-271): the app
# installed on this PC may run on another port than 8000 (the installer
# lets one choose it), and a page served by this PC itself is no stranger.
# Other names - the app behind a reverse proxy - are released by the
# user (O-90): the app's settings page opens the link
# "nfc-pc-helfer:freigeben/<address>", this program asks in a Windows
# dialog and notes the address in ADRESSEN_DATEI. No name is built in.
# NFC_HELFER_ORIGINS (comma-separated) still adds names for development.
LOKALE_NAMEN = {"localhost", "127.0.0.1", "::1"}  # as urlparse gives the name
ADRESSEN_DATEI = LOG_DATEI.parent / "nfc-pc-helfer-adressen.txt"


def erlaubte_origins() -> set[str]:
    """The released addresses: one per line in ADRESSEN_DATEI, plus
    NFC_HELFER_ORIGINS. Read on every request, so a release takes effect
    in the running helper at once, without a restart."""
    namen = {o.strip() for o in os.environ.get("NFC_HELFER_ORIGINS", "").split(",") if o.strip()}
    try:
        namen |= {z.strip() for z in ADRESSEN_DATEI.read_text(encoding="utf-8").splitlines() if z.strip()}
    except OSError:
        pass
    return namen

WARTEZEIT_SEKUNDEN = 15

GET_UID = [0xFF, 0xCA, 0x00, 0x00, 0x00]
READ_PAGE = lambda seite: [0xFF, 0xB0, 0x00, seite, 0x04]
WRITE_PAGE = lambda seite, vier_byte: [0xFF, 0xD6, 0x00, seite, 0x04] + list(vier_byte)

TNF_WELL_KNOWN = 0x01
TYP_URI = 0x55  # 'U'
TYP_TEXT = 0x54  # 'T'
URI_PRAEFIX_HTTP = 0x03  # "http://"
URI_PRAEFIX_HTTPS = 0x04  # "https://"


class KeinTagError(Exception):
    pass


def _reader_verbinden():
    gefundene = readers()
    if not gefundene:
        raise RuntimeError("Kein NFC-Leser gefunden.")
    verbindung = gefundene[0].createConnection()
    ende = time.monotonic() + WARTEZEIT_SEKUNDEN
    while time.monotonic() < ende:
        try:
            verbindung.connect()
            return verbindung
        except Exception:
            time.sleep(0.3)
    raise KeinTagError("Kein Tag erkannt (Zeitlimit erreicht).")


def _seiten_lesen(verbindung, anzahl: int) -> bytes:
    ergebnis = bytearray()
    for seite in range(anzahl):
        daten, sw1, sw2 = verbindung.transmit(READ_PAGE(seite))
        if (sw1, sw2) != (0x90, 0x00):
            break
        ergebnis.extend(daten)
    return bytes(ergebnis)


def _ndef_nachricht_lesen(verbindung) -> bytes | None:
    """User area from page 4 on (the first 4 pages are UID/lock/CC on
    NTAG/Mifare Ultralight); returns only the actual NDEF record part
    from the TLV, without length byte(s) and terminator."""
    # Read a generous number of pages (URL + text ID do not always fit
    # together in the first 48 bytes of the user area) - reading stops by
    # itself when the end of the tag is reached (see _seiten_lesen).
    rohdaten = _seiten_lesen(verbindung, 64)[16:]
    if not rohdaten or rohdaten[0] != 0x03:
        return None
    laenge = rohdaten[1]
    return rohdaten[2 : 2 + laenge]


def _ndef_records_parsen(nachricht: bytes) -> list[tuple[int, bytes]]:
    """Short-form NDEF records (SR=1, no ID field) one after another until
    ME is set - enough for the small messages we write ourselves or that
    the app flow produces."""
    records = []
    pos = 0
    while pos < len(nachricht):
        header = nachricht[pos]
        tnf = header & 0x07
        kurz = header & 0x10
        if not kurz:
            break  # long records do not occur here
        typ_laenge = nachricht[pos + 1]
        nutzlast_laenge = nachricht[pos + 2]
        typ = nachricht[pos + 3 : pos + 3 + typ_laenge]
        start = pos + 3 + typ_laenge
        nutzlast = nachricht[start : start + nutzlast_laenge]
        if tnf == TNF_WELL_KNOWN and typ_laenge == 1:
            records.append((typ[0], nutzlast))
        pos = start + nutzlast_laenge
        if header & 0x40:  # ME-Bit
            break
    return records


def vorhandene_text_id_lesen(verbindung) -> str | None:
    nachricht = _ndef_nachricht_lesen(verbindung)
    if not nachricht:
        return None
    for typ, nutzlast in _ndef_records_parsen(nachricht):
        if typ == TYP_TEXT and nutzlast:
            lang_laenge = nutzlast[0] & 0x3F
            return nutzlast[1 + lang_laenge :].decode("utf-8", errors="replace")
    return None


# Abbreviations of the URI record (NFC Forum URI RTD), the ones that occur.
URI_PRAEFIXE = {0x00: "", 0x01: "http://www.", 0x02: "https://www.", 0x03: "http://", 0x04: "https://"}


def vorhandene_adresse_lesen(verbindung) -> str | None:
    """The address on the tag (URI record) - it shows which installation
    wrote the tag (E-279)."""
    nachricht = _ndef_nachricht_lesen(verbindung)
    if not nachricht:
        return None
    for typ, nutzlast in _ndef_records_parsen(nachricht):
        if typ == TYP_URI and nutzlast:
            praefix = URI_PRAEFIXE.get(nutzlast[0])
            if praefix is None:
                return None
            return praefix + nutzlast[1:].decode("utf-8", errors="replace")
    return None


def _record_bauen(typ: int, nutzlast: bytes, erster: bool, letzter: bool) -> bytes:
    header = 0x10  # SR=1, TNF=well-known (0x01) is added right after
    header |= TNF_WELL_KNOWN
    if erster:
        header |= 0x80
    if letzter:
        header |= 0x40
    return bytes([header, 1, len(nutzlast), typ]) + nutzlast


def _uri_nutzlast_bauen(url: str) -> bytes:
    # Only the two schemes that actually occur in the app are
    # abbreviated (real operation: always https, E-25 - local testing also
    # without a reverse proxy via http://localhost); everything else unabbreviated.
    if url.startswith("https://"):
        return bytes([URI_PRAEFIX_HTTPS]) + url[len("https://") :].encode("utf-8")
    if url.startswith("http://"):
        return bytes([URI_PRAEFIX_HTTP]) + url[len("http://") :].encode("utf-8")
    return bytes([0x00]) + url.encode("utf-8")


def _ndef_nachricht_bauen(url: str, tag_id: str) -> bytes:
    url_nutzlast = _uri_nutzlast_bauen(url)
    text_nutzlast = bytes([0x02]) + b"en" + tag_id.encode("utf-8")  # status byte: UTF-8, 2-byte language code
    records = _record_bauen(TYP_URI, url_nutzlast, True, False) + _record_bauen(
        TYP_TEXT, text_nutzlast, False, True
    )
    tlv = bytes([0x03, len(records)]) + records + bytes([0xFE])
    rest = len(tlv) % 4
    if rest:
        tlv += bytes(4 - rest)
    return tlv


def tag_lesen() -> dict:
    verbindung = _reader_verbinden()
    try:
        return {
            "vorhandene_id": vorhandene_text_id_lesen(verbindung),
            "adresse": vorhandene_adresse_lesen(verbindung),
        }
    finally:
        verbindung.disconnect()


def tag_schreiben(url: str, tag_id: str) -> dict:
    verbindung = _reader_verbinden()
    try:
        nachricht = _ndef_nachricht_bauen(url, tag_id)
        for i in range(0, len(nachricht), 4):
            seite = 4 + i // 4
            _, sw1, sw2 = verbindung.transmit(WRITE_PAGE(seite, nachricht[i : i + 4]))
            if (sw1, sw2) != (0x90, 0x00):
                raise RuntimeError(f"Schreiben fehlgeschlagen auf Seite {seite} (SW={sw1:02X}{sw2:02X}).")
        return {"ok": True}
    finally:
        verbindung.disconnect()


def _leere_nachricht_bauen(alte_laenge: int) -> bytes:
    """An NDEF message with one empty record (what phones write when they
    "erase" a tag), padded with zeros over the whole length of the old
    message - so the old address is really gone from the tag, not only
    hidden behind the new end marker (E-293)."""
    tlv = bytes([0x03, 0x03, 0xD0, 0x00, 0x00, 0xFE])  # TLV, empty record (MB+ME+SR, TNF empty), end
    laenge = max(len(tlv), alte_laenge)
    laenge += (4 - laenge % 4) % 4
    return tlv + bytes(laenge - len(tlv))


def tag_leeren() -> dict:
    """Erases the tag on the reader (E-293): afterwards it carries no
    address and no ID any more."""
    verbindung = _reader_verbinden()
    try:
        alt = _ndef_nachricht_lesen(verbindung)
        # old TLV: type, length byte, message, end marker
        nachricht = _leere_nachricht_bauen(len(alt) + 3 if alt else 0)
        for i in range(0, len(nachricht), 4):
            seite = 4 + i // 4
            _, sw1, sw2 = verbindung.transmit(WRITE_PAGE(seite, nachricht[i : i + 4]))
            if (sw1, sw2) != (0x90, 0x00):
                raise RuntimeError(f"Leeren fehlgeschlagen auf Seite {seite} (SW={sw1:02X}{sw2:02X}).")
        return {"ok": True}
    finally:
        verbindung.disconnect()


def leser_status() -> dict:
    gefundene = readers()
    if not gefundene:
        return {"bereit": False, "leser": None, "version": HELFER_VERSION}
    return {"bereit": True, "leser": str(gefundene[0]), "version": HELFER_VERSION}


def ist_origin(origin: str | None) -> bool:
    """Whether `origin` is a bare web address: http(s), name, optional
    port - nothing else (no path, no user, no query)."""
    if not origin:
        return False
    teile = urlparse(origin)
    if teile.scheme not in ("http", "https") or not teile.netloc:
        return False
    if teile.path or teile.params or teile.query or teile.fragment or teile.username or teile.password:
        return False
    try:
        teile.port  # a broken port is no address
    except ValueError:
        return False
    return origin == f"{teile.scheme}://{teile.netloc}"


def origin_erlaubt(origin: str | None) -> bool:
    """Whether a page from `origin` may use the reader: a released
    address, or any address on this PC (E-271)."""
    if not ist_origin(origin):
        return False
    if origin in erlaubte_origins():
        return True
    teile = urlparse(origin)
    return (teile.hostname or "") in LOKALE_NAMEN


class Handler(BaseHTTPRequestHandler):
    def _origin_pruefen(self) -> str | None:
        origin = self.headers.get("Origin")
        return origin if origin_erlaubt(origin) else None

    def _cors_header_setzen(self, origin: str) -> None:
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Vary", "Origin")

    def _json_antwort(self, status: int, inhalt: dict, origin: str | None) -> None:
        rohtext = json.dumps(inhalt).encode("utf-8")
        self.send_response(status)
        if origin:
            self._cors_header_setzen(origin)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(rohtext)))
        self.end_headers()
        self.wfile.write(rohtext)

    def do_OPTIONS(self) -> None:  # CORS preflight
        origin = self._origin_pruefen()
        self.send_response(204 if origin else 403)
        if origin:
            self._cors_header_setzen(origin)
        self.end_headers()

    def do_GET(self) -> None:
        origin = self._origin_pruefen()
        pfad = urlparse(self.path).path
        fremd = self.headers.get("Origin")
        if origin is None and pfad == "/status" and ist_origin(fremd):
            # A page not released yet learns only this: the helper runs,
            # its address is not released (O-90) - so the app can offer
            # the release. Nothing about the reader, no reading.
            self._json_antwort(200, {"freigegeben": False, "version": HELFER_VERSION}, fremd)
            return
        if origin is None:
            self._json_antwort(403, {"fehler": "Unbekannter Ursprung."}, None)
            return
        if pfad == "/status":
            self._json_antwort(200, leser_status(), origin)
        else:
            self._json_antwort(404, {"fehler": "Unbekannter Pfad."}, origin)

    def do_POST(self) -> None:
        origin = self._origin_pruefen()
        if origin is None:
            self._json_antwort(403, {"fehler": "Unbekannter Ursprung."}, None)
            return
        pfad = urlparse(self.path).path
        laenge = int(self.headers.get("Content-Length", "0"))
        rohdaten = self.rfile.read(laenge) if laenge else b"{}"
        try:
            body = json.loads(rohdaten or b"{}")
        except json.JSONDecodeError:
            body = {}

        try:
            if pfad == "/lesen":
                self._json_antwort(200, tag_lesen(), origin)
            elif pfad == "/schreiben":
                ergebnis = tag_schreiben(body.get("url", ""), body.get("tag_id", ""))
                self._json_antwort(200, ergebnis, origin)
            elif pfad == "/leeren":
                self._json_antwort(200, tag_leeren(), origin)
            else:
                self._json_antwort(404, {"fehler": "Unbekannter Pfad."}, origin)
        except KeinTagError as fehler:
            self._json_antwort(408, {"fehler": str(fehler)}, origin)
        except Exception as fehler:  # e.g. reader not found/disconnected
            self._json_antwort(500, {"fehler": str(fehler)}, origin)

    def log_message(self, format: str, *args) -> None:  # own, terser logging
        _log("[nfc-pc-helfer] " + (format % args))


# Automatic start with Windows (only relevant for the .exe packed with
# PyInstaller, not for "python nfc_pc_helfer.py" during development) - a
# copy directly in the Autostart folder is enough, Windows starts .exe
# files in there by itself, no shortcut and no further dependency (e.g.
# pywin32) needed. The copy itself is also the marker "already set up" -
# if it exists, the user is not asked again; deleting it is also the
# uninstall.
def _autostart_ziel() -> Path:
    return (
        Path(os.environ["APPDATA"])
        / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
        / "Filament Depot NFC-PC-Helfer.exe"
    )


def _zustimmung_einholen() -> bool:
    text = (
        "Der NFC-PC-Helfer moechte sich einmalig einrichten:\n\n"
        "- eine Kopie von sich selbst im Windows-Autostart ablegen;\n"
        "- laeuft danach ab jedem Windows-Start automatisch im\n"
        "  Hintergrund mit, aber NUR, solange beim Start ein\n"
        "  NFC-Leser gefunden wird - sonst beendet er sich gleich\n"
        "  wieder von selbst (ca. 25 MB Arbeitsspeicher, keine\n"
        "  Prozessorlast im Leerlauf, waehrend er laeuft);\n"
        "- eine eigene Adresse (nfc-pc-helfer:...) anmelden, damit die\n"
        "  Filament Depot ihn bei Bedarf (z. B. Leser erst\n"
        "  nachtraeglich angeschlossen) mit deiner Bestaetigung neu\n"
        "  starten kann, ohne dass du ihn selbst suchen musst;\n"
        "- kein weiterer manueller Start mehr noetig.\n\n"
        "Rueckgaengig machen: die Datei im Autostart-Ordner loeschen.\n\n"
        "Jetzt einrichten?"
    )
    MB_YESNO = 0x04
    MB_ICONQUESTION = 0x20
    IDYES = 6
    antwort = ctypes.windll.user32.MessageBoxW(
        0, text, "Filament Depot – NFC-PC-Helfer", MB_YESNO | MB_ICONQUESTION
    )
    return antwort == IDYES


# Own URL scheme (like "mailto:" or "tel:"), registered only in the own
# account (HKEY_CURRENT_USER, no admin rights needed) - this lets a link
# in the roll page start the service again (e.g. after the reader was
# plugged in only after Windows started); the browser asks once for
# confirmation (feedback from Peter, 2026-11-26).
PROTOKOLL_NAME = "nfc-pc-helfer"


def _protokoll_registrieren(exe_pfad: Path) -> None:
    import winreg

    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"Software\\Classes\\{PROTOKOLL_NAME}") as schluessel:
        winreg.SetValueEx(schluessel, "", 0, winreg.REG_SZ, "URL:NFC-PC-Helfer")
        winreg.SetValueEx(schluessel, "URL Protocol", 0, winreg.REG_SZ, "")
    befehl = f'"{exe_pfad}" "%1"'
    with winreg.CreateKey(
        winreg.HKEY_CURRENT_USER, f"Software\\Classes\\{PROTOKOLL_NAME}\\shell\\open\\command"
    ) as schluessel:
        winreg.SetValueEx(schluessel, "", 0, winreg.REG_SZ, befehl)


# Which version lies in the Autostart folder (E-289). Written on setup and
# on every update. Copies set up before version 4 have no such file - they
# count as version 0, i.e. older than any program that knows this file.
VERSIONS_DATEI = LOG_DATEI.parent / "nfc-pc-helfer-version.txt"


def _installierte_version() -> int:
    try:
        return int(VERSIONS_DATEI.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return 0


def _version_merken() -> None:
    try:
        VERSIONS_DATEI.parent.mkdir(parents=True, exist_ok=True)
        VERSIONS_DATEI.write_text(HELFER_VERSION, encoding="utf-8")
    except OSError as fehler:
        _log(f"Version nicht gespeichert: {fehler}")


def _aktualisieren_erlaubt(alt: int) -> bool:
    alt_text = str(alt) if alt else "3 oder aelter"
    text = (
        f"Im Autostart ist eine aeltere Version des NFC-PC-Helfers\n"
        f"eingerichtet (Version {alt_text}).\n\n"
        f"Durch diese Version ({HELFER_VERSION}) ersetzen?\n\n"
        "Die alte Version wird dafuer beendet; danach laeuft die neue\n"
        "wie bisher bei jedem Windows-Start mit."
    )
    MB_YESNO = 0x04
    MB_ICONQUESTION = 0x20
    IDYES = 6
    antwort = ctypes.windll.user32.MessageBoxW(
        0, text, "Filament Depot – NFC-PC-Helfer", MB_YESNO | MB_ICONQUESTION
    )
    return antwort == IDYES


def _meldung(text: str) -> None:
    MB_ICONWARNING = 0x30
    ctypes.windll.user32.MessageBoxW(0, text, "Filament Depot – NFC-PC-Helfer", MB_ICONWARNING)


def _laufende_kopie_beenden(ziel: Path) -> None:
    """End the helper started from the Autostart folder - only processes of
    exactly that file name, never this program itself (it runs from the
    download, under another name)."""
    subprocess.run(
        ["taskkill", "/F", "/IM", ziel.name],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def _kopieren_mit_wiederholung(ziel: Path) -> bool:
    """Windows may keep the file locked for a moment after its process has
    ended (seen when updating by hand, 2026-12-12) - try again for a while."""
    for _ in range(15):
        try:
            shutil.copy2(sys.executable, ziel)
            return True
        except OSError:
            time.sleep(1)
    return False


def _autostart_einrichten_falls_noetig() -> bool:
    """Set up the copy in the Autostart folder, or replace an older one
    (E-289). Returns True if this process should end right away, because
    the updated copy was started in its place."""
    if not getattr(sys, "frozen", False):
        return False  # runs as a .py script, not as a packed .exe - nothing to do
    ziel = _autostart_ziel()
    if ziel.exists():
        if Path(sys.executable).resolve() == ziel.resolve():
            return False  # this IS the set-up copy (normal Windows start)
        alt = _installierte_version()
        if alt >= int(HELFER_VERSION):
            return False  # same or newer one set up - nothing to replace
        if not _aktualisieren_erlaubt(alt):
            return False  # declined - runs this time anyway, the old copy stays
        _laufende_kopie_beenden(ziel)
        if not _kopieren_mit_wiederholung(ziel):
            _log("Aktualisieren fehlgeschlagen: Datei im Autostart blieb gesperrt.")
            _meldung(
                "Die alte Version liess sich nicht ersetzen (Datei gesperrt).\n"
                "Bitte den PC neu starten und diese Datei noch einmal oeffnen."
            )
            return True
        _version_merken()
        try:
            _protokoll_registrieren(ziel)
        except Exception as fehler:
            _log(f"Protokoll-Registrierung fehlgeschlagen: {fehler}")
        _log(f"Aktualisiert von Version {alt or '3 oder aelter'} auf {HELFER_VERSION}.")
        # From now on the copy in the Autostart folder runs, not the
        # download - so the downloaded file can be deleted.
        subprocess.Popen([str(ziel)], close_fds=True)
        return True
    if not _zustimmung_einholen():
        return False  # declined - runs this time anyway, just without autostart
    ziel.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(sys.executable, ziel)
    _version_merken()
    try:
        _protokoll_registrieren(ziel)
    except Exception as fehler:
        _log(f"Protokoll-Registrierung fehlgeschlagen: {fehler}")
    return False


# Should not hang around unused in the background if no reader is
# plugged in at all (feedback from Peter, 2026-11-26) - a short wait
# after the start in case Windows is still detecting the USB reader,
# then quit. A reader plugged in only DURING the session does not
# "wake up" the program (yet) - that would need listening for USB
# plug events, deliberately not built (see O-38).
WARTEZEIT_AUF_LESER_SEKUNDEN = 90
PRUEF_INTERVALL_SEKUNDEN = 5


def _auf_leser_warten_oder_beenden() -> bool:
    if os.environ.get("NFC_HELFER_IMMER_LAUFEN") == "1":
        return True  # development escape hatch, see README
    ende = time.monotonic() + WARTEZEIT_AUF_LESER_SEKUNDEN
    while True:
        if leser_status()["bereit"]:
            return True
        if time.monotonic() >= ende:
            return False
        time.sleep(PRUEF_INTERVALL_SEKUNDEN)


FREIGABE_PRAEFIX = f"{PROTOKOLL_NAME}:freigeben/"


def adresse_freigeben(link: str, fragen=None) -> bool:
    """Release the address in a link "nfc-pc-helfer:freigeben/<address>"
    (O-90), after asking in a Windows dialog. Returns True if it was
    added. The address must be a bare web address; anything else is
    refused without asking. `fragen` replaces the dialog in tests."""
    origin = unquote(link[len(FREIGABE_PRAEFIX):]).rstrip("/")
    if not ist_origin(origin):
        _log(f"Freigabe abgelehnt, keine Adresse: {link!r}")
        return False
    if origin in erlaubte_origins():
        return True
    if not (fragen or _freigabe_fragen)(origin):
        _log(f"Freigabe nicht bestaetigt: {origin}")
        return False
    ADRESSEN_DATEI.parent.mkdir(parents=True, exist_ok=True)
    with ADRESSEN_DATEI.open("a", encoding="utf-8") as datei:
        datei.write(origin + "\n")
    _log(f"Adresse freigegeben: {origin}")
    return True


def _freigabe_fragen(origin: str) -> bool:
    text = (
        "Darf Filament Depot unter\n\n"
        f"    {origin}\n\n"
        "den NFC-Leser an diesem PC benutzen?\n\n"
        "Nur zustimmen, wenn du das gerade selbst in der\n"
        "Filament Depot angestossen hast.\n\n"
        f"Rueckgaengig machen: die Zeile aus\n{ADRESSEN_DATEI}\nloeschen."
    )
    MB_YESNO = 0x04
    MB_ICONQUESTION = 0x20
    MB_DEFBUTTON2 = 0x100  # "Nein" is the default
    IDYES = 6
    antwort = ctypes.windll.user32.MessageBoxW(
        0, text, "Filament Depot – NFC-PC-Helfer", MB_YESNO | MB_ICONQUESTION | MB_DEFBUTTON2
    )
    return antwort == IDYES


def main() -> None:
    # Started through the link of the app's settings page: only release
    # the address, the helper already running picks it up by itself.
    if len(sys.argv) > 1 and sys.argv[1].startswith(FREIGABE_PRAEFIX):
        adresse_freigeben(sys.argv[1])
        return
    if _autostart_einrichten_falls_noetig():
        return
    if not _auf_leser_warten_oder_beenden():
        _log("Kein NFC-Leser gefunden - beendet sich wieder (kein Dauerbetrieb ohne Geraet).")
        return
    status = leser_status()
    _log(f"NFC-Leser gefunden: {status['leser']}")
    _log(f"Erlaubte Adressen: dieser PC (jeder Port), {', '.join(sorted(erlaubte_origins())) or 'sonst keine'}")
    _log(f"Laeuft auf http://127.0.0.1:{PORT} (Version {HELFER_VERSION})")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
