"""Tests for the core workflows.

Each test starts from an empty installation. They cover what broke
unnoticed before the review of 2026-11-27 (E-205 to E-211) and the basic
rules of the app (stock is counted from rolls, a module that is switched
off is really off).
"""

from __future__ import annotations

import json
import re

from seiten import (
    ADMIN,
    HTML,
    alle_seiten,
    anmelden,
    anmeldung_einrichten,
    beispieldaten,
    module_schalten,
    nicht_erfasste_routen,
)


def bestand(client, product_id: int, location_id: int) -> int | None:
    """Stock figure of one sort as the stock overview shows it."""
    seite = client.get(f"/?location_id={location_id}", headers=HTML).text
    for zeile in re.findall(r"<tr[^>]*>.*?</tr>", seite, flags=re.S):
        if f'href="/sorten/{product_id}"' in zeile:
            return int(re.search(r'data-label="Bestand" data-sort-value="(\d+)"', zeile).group(1))
    return None


def hilfe_kapitel(client) -> list[str]:
    seite = client.get("/hilfe", headers=HTML).text
    return sorted(set(re.findall(r'href="/hilfe/([a-z0-9-]+)"', seite)))


# --- every page -------------------------------------------------------


def test_jede_seite_ist_im_verzeichnis(neue_installation):
    """A new page must be added to tests/seiten.py - otherwise rules that
    apply to every page would silently not be checked on it."""
    client = neue_installation()
    seiten = alle_seiten(hilfe_kapitel(client))
    assert nicht_erfasste_routen(client.app, seiten) == []


def test_frische_installation_jede_seite_antwortet(neue_installation):
    """Without any data no page may end in an error."""
    client = neue_installation()
    for adresse in ["/", "/sorten", "/sorten/neu", "/rollen/neu", "/etiketten", "/hilfe", "/einstellungen",
                    "/einstellungen/module", "/einstellungen/anmeldung", "/einstellungen/datensicherung",
                    "/standorte", "/lager", "/hersteller", "/materialien", "/spulentypen",
                    "/bestand-zusammenfassung", "/rollen", "/wareneingang", "/wareneingang/positionen",
                    "/wareneingang/bambu-bestellmail"]:
        antwort = client.get(adresse, headers=HTML)
        assert antwort.status_code == 200, f"{adresse}: {antwort.status_code}"


def test_mit_daten_jede_seite_antwortet(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    seiten = [s for s in alle_seiten(hilfe_kapitel(client)) if s.phase == "offen"]
    for seite in seiten:
        antwort = client.get(seite.url, headers=HTML)
        erwartet = 404 if seite.name == "fehlerseite" else 200
        assert antwort.status_code == erwartet, f"{seite.name} ({seite.url}): {antwort.status_code}"
        assert "<nav" in antwort.text, f"{seite.name}: ohne Navigation"


# --- rolls and stock --------------------------------------------------


def test_bestand_wird_aus_rollen_gezaehlt(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    # Sort 1 at location 1: three rolls recorded, one of them consumed.
    assert bestand(client, 1, 1) == 2
    client.post("/rollen/2/verbraucht")
    assert bestand(client, 1, 1) == 1
    # Moving a roll changes the stock of both locations.
    client.post("/rollen/3/umlagern", data={"location_id": "2"})
    assert bestand(client, 1, 1) == 0
    assert bestand(client, 1, 2) == 1


def test_sammel_erfassung_legt_beim_neuladen_nichts_doppelt_an(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    vorher = bestand(client, 2, 2)
    antwort = client.post(
        "/rollen/neu", data={"product_id": "2", "location_id": "2", "supply_type": "spool", "quantity": "3"}
    )
    assert antwort.status_code == 303
    ergebnis = antwort.headers["location"]
    assert ergebnis.startswith("/rollen/erfasst?ids=")
    for _ in range(3):  # reloading the result page
        assert client.get(ergebnis, headers=HTML).status_code == 200
    assert bestand(client, 2, 2) == vorher + 3


def test_mindestbestand_unterschreitung_steht_als_text_da(neue_installation):
    client = neue_installation()
    beispieldaten(client)  # stock 2, minimum 5
    assert "unter Mindestbestand" in client.get("/?location_id=1", headers=HTML).text

    def mindestens(anzahl: int) -> str:
        client.post(
            "/bestand/einstellung",
            data={"product_id": "1", "location_id": "1", "minimum_stock": str(anzahl), "reorder_quantity": "2"},
        )
        return client.get("/?location_id=1", headers=HTML).text

    # Of the 2 rolls one is opened: only the packed one counts towards the
    # minimum stock (E-308), and the stock says how many are opened.
    seite = mindestens(2)
    assert "unter Mindestbestand" in seite
    assert "(1 offen)" in seite
    assert "unter Mindestbestand" not in mindestens(1)


def test_rolle_loeschen_nur_solange_verpackt(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    client.post("/rollen/2/loeschen")  # in use: must stay
    assert client.get("/rollen/2", headers=HTML).status_code == 200
    client.post("/rollen/3/loeschen")  # packed: is deleted
    assert client.get("/rollen/3", headers=HTML).status_code == 404


def test_ausgepackte_rolle_laesst_sich_wieder_verpacken(neue_installation):
    """E-249: "Auspacken" by mistake has a way back - so it needs no
    question (E-248), and the roll can be deleted again afterwards."""
    client = neue_installation()
    beispieldaten(client)

    # roll 3 is packed: no way back is offered, and asking for it changes nothing
    seite = client.get("/rollen/3", headers=HTML).text
    assert "/rollen/3/verpacken" not in seite and ">Auspacken<" in seite
    client.post("/rollen/3/verpacken")
    assert ">Auspacken<" in client.get("/rollen/3", headers=HTML).text

    client.post("/rollen/3/auspacken")
    seite = client.get("/rollen/3", headers=HTML).text
    assert ">Wieder verpacken<" in seite and "In Nutzung seit:" in seite
    # in use: the bin stays in the row, locked, and says why (E-264)
    assert re.search(r'aria-label="Rolle #3 löschen"\s+disabled aria-describedby="sperr-grund-loeschen"', seite)
    assert 'id="sperr-grund-loeschen">Nur eine verpackte Rolle lässt sich löschen.</p>' in seite

    antwort = client.post("/rollen/3/verpacken")
    assert antwort.status_code == 303 and antwort.headers["location"] == "/rollen/3"
    seite = client.get("/rollen/3", headers=HTML).text
    assert ">Auspacken<" in seite and "In Nutzung seit:" not in seite
    assert "/rollen/3/loeschen" in seite and "sperr-grund-loeschen" not in seite  # packed again: may be deleted
    assert "Tag testtag01" in seite  # the tag stays with the roll

    # a consumed roll stays consumed
    client.post("/rollen/1/verpacken")
    seite = client.get("/rollen/1", headers=HTML).text
    assert "Verbraucht seit:" in seite and "/rollen/1/verpacken" not in seite

    client.cookies.set("sprache", "en")
    assert ">Pack again<" in client.get("/rollen/2", headers=HTML).text


# --- backup -----------------------------------------------------------


def test_sicherung_laesst_sich_in_leere_installation_einspielen(neue_installation):
    quelle = neue_installation()
    beispieldaten(quelle)
    sicherung = quelle.get("/einstellungen/export").content
    inhalt = json.loads(sicherung)
    assert len(inhalt["items"]) == 4 and len(inhalt["storages"]) == 2

    ziel = neue_installation()  # from here on `quelle` must not be used any more
    antwort = ziel.post("/einstellungen/import", files={"datei": ("sicherung.json", sicherung, "application/json")})
    assert "erfolg=" in antwort.headers["location"], antwort.headers["location"]
    assert bestand(ziel, 1, 1) == 2
    assert "Kiste 1" in ziel.get("/rollen/3", headers=HTML).text  # storage came along
    # A second import must be refused: the database is no longer empty.
    antwort = ziel.post("/einstellungen/import", files={"datei": ("sicherung.json", sicherung, "application/json")})
    assert "fehler=" in antwort.headers["location"]


# --- error pages ------------------------------------------------------


def test_fehler_erscheinen_als_seite_der_app(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    antwort = client.get("/rollen/99999", headers=HTML)
    assert antwort.status_code == 404
    assert "Rolle nicht gefunden" in antwort.text and "<nav" in antwort.text
    assert client.get("/gibt-es-nicht", headers=HTML).status_code == 404
    # Scripts of the app itself (fetch) still get JSON.
    assert client.get("/rollen/99999").json() == {"detail": "Rolle nicht gefunden"}
    # Nonsense in the address is treated as "not given".
    assert client.get("/?location_id=abc", headers=HTML).status_code == 200


def test_umbenennen_auf_vorhandenen_namen_gibt_meldung(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    antwort = client.post("/materialien/2/bearbeiten", data={"name": "PLA"})
    assert antwort.status_code == 303 and "fehler=" in antwort.headers["location"]
    antwort = client.post("/materialien/2/bearbeiten", data={"name": ""})
    assert "fehler=" in antwort.headers["location"]
    client.post("/spulentypen", data={"label": "Karton", "empty_weight_g": "180"})
    antwort = client.post("/spulentypen/2/bearbeiten", data={"label": "Kunststoff grau", "empty_weight_g": "180"})
    assert "fehler=" in antwort.headers["location"]


# --- login ------------------------------------------------------------


def test_anmeldung_laesst_sich_auf_frischer_installation_einschalten(neue_installation):
    client = neue_installation()
    anmeldung_einrichten(client)
    assert client.get("/", headers=HTML).status_code == 200  # logged in as admin
    client.cookies.clear()
    antwort = client.get("/", headers=HTML)
    assert antwort.status_code == 303 and antwort.headers["location"].startswith("/anmelden")


def test_zugriff_per_tag_ohne_anmeldung_erlaubt_alles_ausser_loeschen(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    anmeldung_einrichten(client)
    client.post("/einstellungen/anmeldung/qr-tag", data={"erlaubt": "on"})
    client.cookies.clear()  # from here on: nobody is logged in

    seite = client.get("/rollen/3", headers=HTML)
    assert seite.status_code == 200
    # delete stays visible but is locked, and the reason stands there (E-259)
    assert re.search(r'aria-label="Rolle #3 löschen"\s+disabled aria-describedby="sperr-grund-loeschen"', seite.text)
    assert '<p class="sperr-grund" id="sperr-grund-loeschen">Löschen geht nur angemeldet.' in seite.text
    assert client.post("/rollen/3/auspacken").headers["location"] == "/rollen/3"
    antwort = client.post("/rollen/4/loeschen")
    assert antwort.headers["location"] == "/anmelden?weiter=/rollen/4"
    assert client.get("/", headers=HTML).status_code == 303  # everything else needs a login

    anmelden(client, ADMIN)
    assert client.get("/rollen/4", headers=HTML).status_code == 200  # still there
    angemeldet = client.get("/rollen/4", headers=HTML).text
    assert "/rollen/4/loeschen" in angemeldet and "sperr-grund-loeschen" not in angemeldet


def test_verbrauchte_rolle_ist_gesperrt_und_sagt_warum(neue_installation):
    """E-259 (O-69): a consumed roll went on offering to be moved, labelled
    and changed. Its actions stay visible, locked, with the reason - and
    the server refuses them the same way."""
    client = neue_installation()
    beispieldaten(client)
    seite = client.get("/rollen/1", headers=HTML).text  # roll 1 is consumed
    assert '<p class="sperr-grund" id="sperr-grund-rolle">Diese Rolle ist verbraucht.' in seite
    aktionen = [
        ("umlagern", {"location_id": "2"}),
        ("lager", {"storage_id": "2"}),
        ("lieferform", {"supply_type": "refill"}),
        ("restmenge", {"remaining_amount": "5", "remaining_unit": "g"}),
        ("etikett-offen", {}),
    ]
    for adresse, daten in aktionen:
        assert f'action="/rollen/1/{adresse}"' in seite, adresse  # still there ...
        antwort = client.post(f"/rollen/1/{adresse}", data=daten)  # ... and refused
        assert antwort.status_code == 303 and antwort.headers["location"].startswith("/rollen/1?fehler="), adresse
    # every button and field of these forms is locked and points to the reason
    gesperrt = re.findall(r'<(button|select|input)\b[^>]*disabled aria-describedby="sperr-grund-rolle"', seite)
    assert sorted(gesperrt) == ["button"] * 7 + ["input"] + ["select"] * 4, gesperrt  # with the bin (E-264)
    # nothing was changed, and the refusal says why
    assert client.get("/rollen/1", headers=HTML).text == seite
    antwort = client.post("/rollen/1/umlagern", data={"location_id": "2"}, follow_redirects=True)
    assert "Diese Rolle ist verbraucht und lässt sich nicht mehr ändern." in antwort.text

    # a roll in stock is not locked
    im_bestand = client.get("/rollen/3", headers=HTML).text
    assert "sperr-grund-rolle" not in im_bestand and "disabled aria-describedby" not in im_bestand


def test_rollenseite_beginnt_mit_status_und_restmenge(neue_installation):
    """E-266: on a phone status and remaining amount stood at the very
    bottom, the QR code - of no use on the device in the hand - at the top.
    One order for every device, in the source, so the keyboard follows it."""
    client = neue_installation()
    beispieldaten(client)
    seite = client.get("/rollen/3", headers=HTML).text
    stellen = [
        seite.index(marke)
        for marke in (
            'class="roll-head"', 'class="roll-row roll-status-row"', 'name="remaining_amount"',
            'action="/rollen/3/umlagern"', 'action="/rollen/3/lieferform"', 'id="tag-schreiben-knopf"',
            'class="qr-box"', 'class="roll-row roll-meta"',
        )
    ]
    assert stellen == sorted(stellen), stellen


# --- list of single rolls (E-238) -------------------------------------


def test_rollen_liste_zeigt_jede_rolle_mit_ihrem_platz(neue_installation):
    client = neue_installation()
    assert "Noch keine Rolle erfasst." in client.get("/rollen", headers=HTML).text

    beispieldaten(client)
    # One more material that is not a variant of PLA, with one roll (#5).
    client.post("/materialien", data={"name": "PETG"})  # 3
    client.post("/sorten/neu", data={"manufacturer_id": "1", "name": "PETG HF", "color_name": "Schwarz", "material_id": "3"})
    client.post("/rollen/neu", data={"product_id": "3", "location_id": "2", "supply_type": "spool", "quantity": "1"})

    def nummern(adresse: str) -> list[int]:
        import re

        return sorted(int(n) for n in re.findall(r">#(\d+)</td>", client.get(adresse, headers=HTML).text))

    seite = client.get("/rollen", headers=HTML).text
    # The menu leads here; the consumed roll #1 is left out by default.
    assert '<a href="/rollen" data-text="Rollen" aria-current="page">Rollen</a>' in seite  # marked: this is the page (E-267)
    assert nummern("/rollen") == [2, 3, 4, 5]
    assert nummern("/rollen?verbraucht=1") == [1, 2, 3, 4, 5]
    # Place and remaining amount stand in the row.
    for text in ("Werkstatt", "Kiste 1", "Keller", "640 g", "Testhersteller PLA Basic, Signalrot"):
        assert text in seite, text

    # Choosing a material also shows its variants (PLA Silk+ counts as
    # PLA) - only base materials are offered.
    assert nummern("/rollen?material=1") == [2, 3, 4]
    assert nummern("/rollen?material=3") == [5]
    # A variant given directly stands for its base material.
    assert nummern("/rollen?material=2") == [2, 3, 4]
    assert '<option value="1" selected' in client.get("/rollen?material=2", headers=HTML).text
    material_feld = seite.split('name="material"')[1].split("</select>")[0]
    assert '<option value="1"' in material_feld and '<option value="3"' in material_feld
    assert '<option value="2"' not in material_feld

    # From the list to the roll and back again, with the filter kept.
    gefiltert = client.get("/rollen?material=3", headers=HTML).text
    assert 'href="/rollen/5?zurueck=/rollen%3Fmaterial%3D3"' in gefiltert
    rolle = client.get("/rollen/5?zurueck=/rollen%3Fmaterial%3D3", headers=HTML).text
    assert 'href="/rollen?material=3"' in rolle

    # Nothing left of a material: said in words, with a way out.
    client.post("/rollen/5/auspacken")
    client.post("/rollen/5/verbraucht")
    leer = client.get("/rollen?material=3", headers=HTML).text
    assert "Keine Rolle passt zu dieser Auswahl." in leer
    assert '<option value="3" selected' in leer  # the field still shows what was chosen
    assert "Alle Rollen zeigen" in leer
    # A made-up or broken value never gives an error page.
    # ... and counts as "all materials".
    for wert in ("99", "abc", ""):
        assert client.get(f"/rollen?material={wert}", headers=HTML).status_code == 200, wert
        assert nummern(f"/rollen?material={wert}") == [2, 3, 4], wert


def test_rollen_liste_auf_englisch(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    client.cookies.set("sprache", "en")
    seite = client.get("/rollen", headers=HTML).text
    for text in ("<h1>Rolls</h1>", '<a href="/rollen" data-text="Rolls" aria-current="page">Rolls</a>', "also show used-up rolls", "all materials"):
        assert text in seite, text


def test_rollen_mit_tag_aber_ohne_lager_finden(neue_installation):
    """E-274 (Peter, 2026-12-01): rolls that got a tag before there were
    storages could not be found to put them away. Column "Tag" and the
    filters for tag and storage."""
    client = neue_installation()
    beispieldaten(client)
    client.post("/rollen/neu", data={"product_id": "1", "location_id": "1", "supply_type": "spool", "quantity": "1"})  # 5, no storage
    client.post("/rollen/5/tag-schreiben", data={"vorhandene_id": "tag5"})

    def nummern(adresse: str) -> list[int]:
        return sorted(int(n) for n in re.findall(r'href="/rollen/(\d+)\?zurueck', client.get(adresse, headers=HTML).text))

    assert nummern("/rollen?tag=mit") == [3, 5]
    assert nummern("/rollen?tag=ohne") == [2, 4]
    assert nummern("/rollen?tag=mit&lager=ohne") == [5]  # Peter's case
    assert nummern("/rollen?lager=1") == [2, 3]
    assert nummern("/rollen?lager=quatsch&tag=quatsch") == [2, 3, 4, 5]  # unknown counts as "all"
    seite = client.get("/rollen?tag=mit&lager=ohne", headers=HTML).text
    assert '<option value="mit" selected>' in seite and '<option value="ohne" selected>keinem Lager zugeordnet' in seite
    assert 'aria-label="Tag zugewiesen"' in seite
    assert "Keine Rolle passt zu dieser Auswahl." in client.get("/rollen?tag=mit&lager=2", headers=HTML).text

    # Putting it away: the default storage of the location is preselected.
    rolle = client.get("/rollen/5", headers=HTML).text
    feld = rolle.split('name="storage_id"')[1].split("</select>")[0]
    assert re.search(r'<option value="1" selected>Kiste 1</option>', feld), feld

    # NFC off: no tag column, no tag filter.
    module_schalten(client, aus=("nfc",))
    ohne = client.get("/rollen", headers=HTML).text
    assert 'name="tag"' not in ohne and 'aria-label="Tag zugewiesen"' not in ohne


def test_einziger_standort_ist_beim_erfassen_gewaehlt(neue_installation):
    client = neue_installation()
    client.post("/standorte", data={"name": "Werkstatt"})
    client.post("/hersteller", data={"name": "Testhersteller"})
    client.post("/materialien", data={"name": "PLA"})
    client.post("/sorten/neu", data={"manufacturer_id": "1", "name": "PLA Basic", "color_name": "Rot", "material_id": "1"})
    seite = client.get("/rollen/neu", headers=HTML).text
    assert re.search(r'<option value="1" selected>Werkstatt</option>', seite)
    client.post("/standorte", data={"name": "Keller"})
    assert not re.search(r'<option value="\d" selected>', client.get("/rollen/neu", headers=HTML).text.split('name="location_id"')[1].split("</select>")[0])


def test_umlagern_erst_ab_zweitem_standort(neue_installation):
    """With a single location there is nowhere to move a roll: the roll
    page offers no "Umlagern" to another location (O-93). With a second
    location it is there."""
    client = neue_installation()
    for adresse, felder in (
        ("/standorte", {"name": "Werkstatt"}),
        ("/hersteller", {"name": "Testhersteller"}),
        ("/materialien", {"name": "PLA"}),
        ("/sorten/neu", {"manufacturer_id": "1", "name": "PLA Basic", "color_name": "Grau", "material_id": "1"}),
        ("/rollen/neu", {"product_id": "1", "location_id": "1", "supply_type": "spool", "quantity": "1"}),
    ):
        antwort = client.post(adresse, data=felder)
        assert antwort.status_code == 303 and "fehler=" not in antwort.headers["location"], adresse
    assert 'action="/rollen/1/umlagern"' not in client.get("/rollen/1", headers=HTML).text
    client.post("/standorte", data={"name": "Keller"})
    assert 'action="/rollen/1/umlagern"' in client.get("/rollen/1", headers=HTML).text
