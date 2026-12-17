"""E-293: remove a tag from a roll - put on the wrong roll, or lost. The
erasing of the tag itself happens in the browser (Web NFC or USB helper,
tests/test_nfc_etiketten.py); here the server side and the page."""

from __future__ import annotations

from seiten import HTML, beispieldaten, module_schalten

JSON = {"Accept": "application/json"}


def _vorbereiten(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    module_schalten(client)
    return client


def test_tag_loesen(neue_installation):
    client = _vorbereiten(neue_installation)
    tag_id = client.post("/rollen/4/tag-schreiben").json()["tag_id"]

    seite = client.get("/rollen/4", headers=HTML).text
    assert f"Tag {tag_id} von dieser Rolle lösen" in seite
    assert 'id="tag-leeren-knopf"' in seite and "Nur Zuordnung lösen" in seite
    assert f'name="tag_id" value="{tag_id}"' in seite
    # A roll without a tag has nothing to remove.
    assert "von dieser Rolle lösen" not in client.get("/rollen/2", headers=HTML).text

    # A stale page (tag changed meanwhile): nothing happens, clear message.
    antwort = client.post("/rollen/4/tag-loesen", data={"tag_id": "falsch"}, headers=JSON)
    assert antwort.status_code == 409 and "Seite neu laden" in antwort.json()["fehler"]
    antwort = client.post("/rollen/4/tag-loesen", data={"tag_id": "falsch"})
    assert antwort.status_code == 303 and "fehler=" in antwort.headers["location"]

    # The form ("only remove assignment") leads back to the roll page.
    antwort = client.post("/rollen/4/tag-loesen", data={"tag_id": tag_id})
    assert antwort.status_code == 303 and antwort.headers["location"] == "/rollen/4"
    seite = client.get("/rollen/4", headers=HTML).text
    assert "Noch kein Tag zugewiesen" in seite and "von dieser Rolle lösen" not in seite
    assert f"Tag {tag_id} von dieser Rolle gelöst" in seite  # history
    assert client.get("/tags/finden", params={"tag_id": tag_id}).json()["status"] == "unbekannt"

    # The tag stays known and can be written for another roll; the
    # history of that roll and of the first one stay apart.
    assert client.post("/rollen/2/tag-schreiben", data={"vorhandene_id": tag_id}).json()["tag_id"] == tag_id
    assert client.get("/tags/finden", params={"tag_id": tag_id}).json()["pfad"] == "/rollen/2"
    assert client.post("/rollen/2/tag-loesen", data={"tag_id": tag_id}, headers=JSON).json() == {"ok": True}


def test_tags_umschreiben_nach_umzug(neue_installation):
    """E-295: after a move to another address the tags are rewritten. The
    page asks /tags/finden for each tag read - a tag written by the old
    address still names its roll there - and writes by itself."""
    client = _vorbereiten(neue_installation)
    # Roll 3 carries testtag01 (example data), written at the old address.
    alt = "https://filament-test.example/rollen/3"
    daten = client.get("/tags/finden", params={"tag_id": "testtag01", "adresse": alt}).json()
    assert daten["status"] == "rolle" and daten["pfad"] == "/rollen/3"
    assert daten["nummer"] == 3 and "Signalrot" in daten["sorte"]

    seite = client.get("/tags/umschreiben", headers=HTML).text
    assert "Umschreiben starten" in seite and 'id="umschreiben-adresse"' in seite
    assert 'href="/tags/umschreiben"' in client.get("/etiketten", headers=HTML).text

    # Module off: page, link and route are gone.
    module_schalten(client, aus=("nfc",))
    assert client.get("/tags/umschreiben", headers=HTML).status_code == 403  # module lock
    assert 'href="/tags/umschreiben"' not in client.get("/etiketten", headers=HTML).text


def test_import_weist_auf_tags_hin(neue_installation):
    """After an import with tags the backup page points to rewriting them."""
    quelle = _vorbereiten(neue_installation)
    sicherung = quelle.get("/einstellungen/export").content
    ziel = neue_installation()
    module_schalten(ziel)
    antwort = ziel.post("/einstellungen/import", files={"datei": ("sicherung.json", sicherung, "application/json")})
    assert antwort.status_code == 303 and "&tags=1" in antwort.headers["location"]
    seite = ziel.get(antwort.headers["location"], headers=HTML).text
    assert "1 Tags kamen mit" in seite and 'href="/tags/umschreiben"' in seite
    # Without an import nothing is said.
    assert "kamen mit" not in ziel.get("/einstellungen/datensicherung?tags=4", headers=HTML).text


def test_tag_umschreiben_bleibt_im_verlauf_unterschieden(neue_installation):
    """Moving a tag straight to another roll still says so in the history
    of the first roll - only removing says "gelöst"."""
    client = _vorbereiten(neue_installation)
    tag_id = client.post("/rollen/4/tag-schreiben").json()["tag_id"]
    client.post("/rollen/2/tag-schreiben", data={"vorhandene_id": tag_id, "bestaetigt": "true"})
    seite = client.get("/rollen/4", headers=HTML).text
    assert f"Tag {tag_id} einer anderen Rolle zugewiesen" in seite
    assert "von dieser Rolle gelöst" not in seite
