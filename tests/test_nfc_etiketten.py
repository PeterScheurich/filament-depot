"""NFC and label modules (E-217): writing tags, the queue, the export.

Example data (tests/seiten.py): sort 1 has roll 1 (consumed), roll 2 (in
use), roll 3 (packed, tag "testtag01"); roll 4 belongs to sort 2. All
rolls that are not consumed still have an open label.
"""

from __future__ import annotations

from pathlib import Path

import csv
import io

from seiten import HTML, beispieldaten, module_schalten


def tag_schreiben(client, rolle: int, **felder) -> dict:
    antwort = client.post(f"/rollen/{rolle}/tag-schreiben", data=felder)
    assert antwort.status_code == 200, antwort.text[:200]
    return antwort.json()


def rollenseite(client, rolle: int) -> str:
    return client.get(f"/rollen/{rolle}", headers=HTML).text


def test_tag_schreiben_neu_wiederholt_und_umhaengen(neue_installation):
    client = neue_installation()
    beispieldaten(client)

    # A roll without a tag gets a new one; asking again gives the same.
    erster = tag_schreiben(client, 4)
    assert len(erster["tag_id"]) == 8 and erster["pfad"] == "/rollen/4"
    assert tag_schreiben(client, 4) == erster
    assert f"Tag {erster['tag_id']}" in rollenseite(client, 4)

    # A tag that still belongs to a roll in stock is not taken away silently.
    antwort = tag_schreiben(client, 2, vorhandene_id="testtag01")
    assert antwort["konflikt"] is True and antwort["rolle_id"] == 3
    assert "Signalrot" in antwort["sortenname"]
    assert "Noch kein Tag zugewiesen" in rollenseite(client, 2)
    assert "Tag testtag01" in rollenseite(client, 3)

    # Only after confirming it moves - and the old roll is without a tag then.
    antwort = tag_schreiben(client, 2, vorhandene_id="testtag01", bestaetigt="true")
    assert antwort == {"tag_id": "testtag01", "pfad": "/rollen/2"}
    assert "Tag testtag01" in rollenseite(client, 2)
    assert "Noch kein Tag zugewiesen" in rollenseite(client, 3)

    # A tag of a consumed roll moves without asking (E-151).
    client.post("/rollen/4/verbraucht")
    assert tag_schreiben(client, 3, vorhandene_id=erster["tag_id"]) == {"tag_id": erster["tag_id"], "pfad": "/rollen/3"}
    # A consumed roll itself gets no tag any more (E-259).
    assert client.post("/rollen/4/tag-schreiben").status_code == 409

    # The history of assignments is kept (A-11): one tag, at most one roll at a time.
    from app.core.db import SessionLocal
    from app.models import TagAssignment

    with SessionLocal() as session:
        zeilen = session.query(TagAssignment).filter(TagAssignment.tag_id == "testtag01").all()
        assert len(zeilen) == 2
        assert sorted(z.item_id for z in zeilen if z.unassigned_at is None) == [2]
        je_tag: dict[str, int] = {}
        for z in session.query(TagAssignment).filter(TagAssignment.unassigned_at.is_(None)):
            je_tag[z.tag_id] = je_tag.get(z.tag_id, 0) + 1
        assert set(je_tag.values()) == {1}

    assert client.post("/rollen/99999/tag-schreiben").status_code == 404


def test_nfc_helfer_seiten(neue_installation):
    client = neue_installation()
    assert client.get("/einstellungen/nfc-pc-helfer", headers=HTML).status_code == 200
    assert "<h1" in client.get("/einstellungen/nfc-pc-helfer/anleitung", headers=HTML).text
    datei = client.get("/einstellungen/nfc-pc-helfer/herunterladen")
    assert datei.status_code == 200 and datei.content[:2] == b"MZ"  # a Windows program


def test_etiketten_warteschlange_export_und_gedruckt(neue_installation):
    client = neue_installation()
    beispieldaten(client)

    def in_liste(abfrage: str = "") -> list[int]:
        seite = client.get(f"/etiketten{abfrage}", headers=HTML).text
        return [rolle for rolle in (1, 2, 3, 4) if f'href="/rollen/{rolle}"' in seite]

    assert in_liste() == [2, 3, 4]  # roll 1 is consumed
    assert in_liste("?eingestellt=true&ohne_tag=true") == [2, 4]  # roll 3 has a tag
    assert in_liste("?eingestellt=true&ohne_etikett=true") == [2, 3, 4]

    # Export for the label printer: one line per roll, with the link for the QR code.
    antwort = client.get("/etiketten/export.csv?item_ids=2&item_ids=3")
    assert antwort.headers["content-type"].startswith("text/csv")
    zeilen = list(csv.reader(io.StringIO(antwort.text)))
    assert zeilen[0] == ["ID", "QR-Code", "Hersteller", "Typ", "Farbe"]
    assert [z[0] for z in zeilen[1:]] == ["2", "3"]
    assert zeilen[1][1].endswith("/rollen/2") and zeilen[1][2:] == ["Testhersteller", "PLA Basic", "Signalrot"]

    from openpyxl import load_workbook

    antwort = client.get("/etiketten/export.xlsx?item_ids=2&item_ids=3")
    blatt = load_workbook(io.BytesIO(antwort.content)).active
    assert [[zelle.value for zelle in zeile] for zeile in blatt.iter_rows()] == zeilen

    # After printing: marked as done, they leave the queue of open labels.
    assert client.post("/etiketten/als-gedruckt", data={"item_ids": ["2", "3"]}).status_code == 303
    assert in_liste("?eingestellt=true&ohne_etikett=true") == [4]
    assert "gedruckt" in rollenseite(client, 2)

    # "Print label" on the roll page puts it back into the queue.
    antwort = client.post("/rollen/2/etikett-offen")
    assert antwort.headers["location"] == "/etiketten"
    assert in_liste("?eingestellt=true&ohne_etikett=true") == [2, 4]


def test_gemeinsame_seite_zeigt_nur_den_teil_des_eingeschalteten_moduls(neue_installation):
    client = neue_installation()
    beispieldaten(client)

    module_schalten(client, aus=("nfc",))
    seite = client.get("/etiketten", headers=HTML)
    assert seite.status_code == 200
    assert '<th scope="col">Etikett</th>' in seite.text and '<th scope="col">Tag</th>' not in seite.text
    assert client.post("/rollen/3/tag-schreiben").status_code == 403

    module_schalten(client, aus=("etikettendruck",))
    seite = client.get("/etiketten", headers=HTML)
    assert seite.status_code == 200
    assert '<th scope="col">Tag</th>' in seite.text and '<th scope="col">Etikett</th>' not in seite.text
    assert client.get("/etiketten/export.csv?item_ids=2", headers=HTML).status_code == 403
    assert client.post("/rollen/2/etikett-offen", headers=HTML).status_code == 403
    # The label state of a roll is still stored and unpacking still works.
    assert client.post("/rollen/3/auspacken").status_code == 303


def test_nfc_helfer_bedient_jede_adresse_dieses_pcs():
    """E-271: the installed app ran on port 8010 and the helper refused it.
    Every address on this PC, any port - nothing else."""
    import importlib.util
    import sys
    import types

    # The helper imports the reader library at the top; it is not needed here.
    sys.modules.setdefault("smartcard", types.ModuleType("smartcard"))
    system = types.ModuleType("smartcard.System")
    system.readers = lambda: []
    sys.modules.setdefault("smartcard.System", system)
    pfad = Path(__file__).resolve().parent.parent / "nfc-pc-helfer" / "nfc_pc_helfer.py"
    spec = importlib.util.spec_from_file_location("nfc_pc_helfer", pfad)
    helfer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helfer)

    for origin in ("http://localhost:8000", "http://localhost:8010", "http://127.0.0.1:8765",
                   "https://localhost", "http://[::1]:8010"):
        assert helfer.origin_erlaubt(origin), origin
    for origin in (None, "", "null", "http://example.com", "http://localhost.example.com:8000",
                   "http://192.168.1.5:8000", "file://", "http://localhost:8000/rollen", "http://user@localhost:8000",
                   "http://localhost:99999"):
        assert not helfer.origin_erlaubt(origin), origin
    assert helfer.HELFER_VERSION == "7"
    helfer_js = (Path(__file__).resolve().parent.parent / "app" / "static" / "nfc_helfer.js").read_text(encoding="utf-8")
    assert 'var VERSION = "7";' in helfer_js  # the pages know the new version (E-278)
    # No address of a real installation is built in any more (O-90).
    assert "scheurich" not in pfad.read_text(encoding="utf-8")


def _helfer_laden(name: str):
    import importlib.util
    import sys
    import types

    sys.modules.setdefault("smartcard", types.ModuleType("smartcard"))
    system = types.ModuleType("smartcard.System")
    system.readers = lambda: []
    sys.modules.setdefault("smartcard.System", system)
    pfad = Path(__file__).resolve().parent.parent / "nfc-pc-helfer" / "nfc_pc_helfer.py"
    spec = importlib.util.spec_from_file_location(name, pfad)
    helfer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helfer)
    return helfer


def test_nfc_helfer_gibt_eine_adresse_nach_rueckfrage_frei(tmp_path, monkeypatch):
    """O-90: the app's address is released through the link
    "nfc-pc-helfer:freigeben/<address>" and a question in a dialog -
    nothing is built in, and only a bare web address is taken."""
    helfer = _helfer_laden("nfc_pc_helfer_freigabe")
    monkeypatch.setattr(helfer, "ADRESSEN_DATEI", tmp_path / "adressen.txt")
    monkeypatch.delenv("NFC_HELFER_ORIGINS", raising=False)
    adresse = "https://filament.example.org"
    gefragt = []

    def ja(origin):
        gefragt.append(origin)
        return True

    assert not helfer.origin_erlaubt(adresse)
    # Declined: nothing is noted.
    assert not helfer.adresse_freigeben("nfc-pc-helfer:freigeben/https%3A%2F%2Ffilament.example.org", lambda o: False)
    assert not helfer.origin_erlaubt(adresse)
    # Confirmed: noted, and in effect at once.
    assert helfer.adresse_freigeben("nfc-pc-helfer:freigeben/https%3A%2F%2Ffilament.example.org", ja)
    assert helfer.origin_erlaubt(adresse) and gefragt == [adresse]
    # A second time it is not asked again; other addresses stay refused.
    assert helfer.adresse_freigeben("nfc-pc-helfer:freigeben/https%3A%2F%2Ffilament.example.org", ja)
    assert gefragt == [adresse] and not helfer.origin_erlaubt("https://anders.example.org")
    # Anything but a bare address is refused without a question.
    for schlecht in ("javascript:alert(1)", "https://x.example/pfad", "https://user@x.example", "file:///c:/", ""):
        assert not helfer.adresse_freigeben("nfc-pc-helfer:freigeben/" + schlecht, ja), schlecht
    assert gefragt == [adresse]
    assert (tmp_path / "adressen.txt").read_text(encoding="utf-8") == adresse + "\n"


def test_nfc_helfer_sagt_einer_fremden_seite_nur_dass_er_laeuft(tmp_path, monkeypatch):
    """A page not released yet gets {freigegeben: false} on /status - so
    the app can offer the release - but no reader name and no reading."""
    import http.client
    import json
    import threading
    from http.server import ThreadingHTTPServer

    helfer = _helfer_laden("nfc_pc_helfer_status")
    monkeypatch.setattr(helfer, "ADRESSEN_DATEI", tmp_path / "adressen.txt")
    monkeypatch.delenv("NFC_HELFER_ORIGINS", raising=False)
    server = ThreadingHTTPServer(("127.0.0.1", 0), helfer.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        def anfrage(methode, pfad, origin):
            verbindung = http.client.HTTPConnection("127.0.0.1", server.server_address[1])
            verbindung.request(methode, pfad, headers={"Origin": origin})
            antwort = verbindung.getresponse()
            return antwort.status, antwort.getheader("Access-Control-Allow-Origin"), json.loads(antwort.read() or b"{}")

        fremd = "https://filament.example.org"
        assert anfrage("GET", "/status", fremd) == (200, fremd, {"freigegeben": False, "version": "7"})
        assert anfrage("POST", "/lesen", fremd)[0] == 403
        assert anfrage("GET", "/status", "https://x.example/pfad")[0] == 403
        status, erlaubt, daten = anfrage("GET", "/status", "http://localhost:8000")
        assert status == 200 and erlaubt == "http://localhost:8000" and "bereit" in daten
    finally:
        server.shutdown()


def test_nfc_helfer_liest_adresse_und_id():
    """E-279: the helper (version 3) reads back the address it wrote, next
    to the tag ID - the inventory page tells tags of another installation
    apart by it. Played with a tag in memory instead of a reader."""
    import importlib.util
    import sys
    import types

    sys.modules.setdefault("smartcard", types.ModuleType("smartcard"))
    system = types.ModuleType("smartcard.System")
    system.readers = lambda: []
    sys.modules.setdefault("smartcard.System", system)
    pfad = Path(__file__).resolve().parent.parent / "nfc-pc-helfer" / "nfc_pc_helfer.py"
    spec = importlib.util.spec_from_file_location("nfc_pc_helfer_lesen", pfad)
    helfer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helfer)

    speicher = bytes(16) + helfer._ndef_nachricht_bauen("https://filament.example/rollen/12", "a1b2c3d4")

    class Tag:
        def transmit(self, befehl):
            seite = befehl[3]
            stueck = speicher[seite * 4 : seite * 4 + 4]
            return (list(stueck), 0x90, 0x00) if len(stueck) == 4 else ([], 0x6A, 0x82)

    assert helfer.vorhandene_text_id_lesen(Tag()) == "a1b2c3d4"
    assert helfer.vorhandene_adresse_lesen(Tag()) == "https://filament.example/rollen/12"

    # E-293: erasing leaves neither ID nor address, and the old bytes are
    # overwritten with zeros, not only hidden behind the end marker.
    speicher = bytearray(speicher + bytes(64))

    class BeschreibbarerTag(Tag):
        def transmit(self, befehl):
            if befehl[1] == 0xD6:  # WRITE_PAGE
                seite = befehl[3]
                speicher[seite * 4 : seite * 4 + 4] = bytes(befehl[5:9])
                return ([], 0x90, 0x00)
            return super().transmit(befehl)

        def disconnect(self):
            pass

    alte_laenge = len(helfer._ndef_nachricht_bauen("https://filament.example/rollen/12", "a1b2c3d4"))
    helfer._reader_verbinden = lambda: BeschreibbarerTag()
    assert helfer.tag_leeren() == {"ok": True}
    assert helfer.vorhandene_text_id_lesen(Tag()) is None
    assert helfer.vorhandene_adresse_lesen(Tag()) is None
    assert speicher[16:22] == bytes([0x03, 0x03, 0xD0, 0x00, 0x00, 0xFE])
    assert speicher[22 : 16 + alte_laenge] == bytes(alte_laenge - 6)


def test_nfc_helfer_ersetzt_aeltere_kopie_im_autostart(tmp_path, monkeypatch):
    """E-289: a newer helper opened from the download replaces an older
    copy in the Autostart folder (after asking), starts it and ends
    itself. Same or newer copy, or the copy itself: nothing happens."""
    import importlib.util
    import sys
    import types

    sys.modules.setdefault("smartcard", types.ModuleType("smartcard"))
    system = types.ModuleType("smartcard.System")
    system.readers = lambda: []
    sys.modules.setdefault("smartcard.System", system)
    pfad = Path(__file__).resolve().parent.parent / "nfc-pc-helfer" / "nfc_pc_helfer.py"
    spec = importlib.util.spec_from_file_location("nfc_pc_helfer_update", pfad)
    helfer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helfer)

    download = tmp_path / "Downloads" / "nfc-pc-helfer.exe"
    download.parent.mkdir()
    download.write_bytes(b"neu")
    ziel = tmp_path / "Startup" / "Filament Depot NFC-PC-Helfer.exe"
    ziel.parent.mkdir()
    ziel.write_bytes(b"alt")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(download))
    monkeypatch.setattr(helfer, "_autostart_ziel", lambda: ziel)
    monkeypatch.setattr(helfer, "VERSIONS_DATEI", tmp_path / "version.txt")
    monkeypatch.setattr(helfer, "_protokoll_registrieren", lambda pfad: None)
    beendet, gestartet, gefragt = [], [], []
    monkeypatch.setattr(helfer, "_laufende_kopie_beenden", lambda pfad: beendet.append(pfad))
    monkeypatch.setattr(helfer.subprocess, "Popen", lambda befehl, **_: gestartet.append(befehl))
    antwort = {"ja": False}

    def fragen(alt):
        gefragt.append(alt)
        return antwort["ja"]

    monkeypatch.setattr(helfer, "_aktualisieren_erlaubt", fragen)

    # Declined: the old copy stays, this one runs on as before.
    assert helfer._autostart_einrichten_falls_noetig() is False
    assert ziel.read_bytes() == b"alt" and gefragt == [0] and not beendet

    # Agreed: old copy ended, replaced, version noted, new copy started.
    antwort["ja"] = True
    assert helfer._autostart_einrichten_falls_noetig() is True
    assert ziel.read_bytes() == b"neu" and beendet == [ziel] and gestartet == [[str(ziel)]]
    assert helfer._installierte_version() == int(helfer.HELFER_VERSION)

    # Same version set up now: no question any more.
    ziel.write_bytes(b"gleich")
    assert helfer._autostart_einrichten_falls_noetig() is False
    assert ziel.read_bytes() == b"gleich" and len(gefragt) == 2

    # The set-up copy itself (normal Windows start): never touches itself.
    helfer.VERSIONS_DATEI.unlink()
    monkeypatch.setattr(sys, "executable", str(ziel))
    assert helfer._autostart_einrichten_falls_noetig() is False and len(gefragt) == 2

def test_badge_fuehrt_bei_fehlender_freigabe_und_altem_helfer_zu_den_einstellungen(neue_installation):
    """The helper runs but cannot help: this address is not released, or
    an old version still runs. Starting it again would not change that -
    the badge names the reason and leads to the helper's settings page
    (feedback from Peter, 2026-12-13). Switched off, the badge is gone."""
    client = neue_installation()
    module_schalten(client)
    seite = client.get("/", headers=HTML).text
    assert "NFC: Adresse nicht freigegeben" in seite and "NFC: Helfer veraltet" in seite
    assert "NfcHelfer.nichtFreigegeben(fehler)" in seite and "NfcHelfer.veraltet(daten)" in seite
    assert 'location.href = "/einstellungen/nfc-pc-helfer"' in seite
    helferseite = client.get("/einstellungen/nfc-pc-helfer", headers=HTML).text
    assert "Version des Helfers ({ist}, erwartet wird {soll})" in helferseite

    module_schalten(client, aus=("nfc",))
    seite = client.get("/", headers=HTML).text
    assert "nfc-status-badge" not in seite and "Adresse nicht freigegeben" not in seite
