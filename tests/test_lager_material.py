"""E-291: default storage per base material. "I store by material - a new
PLA roll should land in the PLA box without thinking about it."

Example data: location 1 "Werkstatt" with "Kiste 1" (default) and
"Kiste 2"; location 2 "Keller" without storages. Material 1 "PLA",
material 2 "PLA Silk+" (variant of PLA). Sort 1 is PLA, sort 2 PLA Silk+.
Rolls 1-3 of sort 1 at location 1, roll 4 of sort 2 at location 2.
"""

from __future__ import annotations

from seiten import HTML, beispieldaten
from test_konnektoren import SEITE as POSITIONEN, positionen_anlegen


def lager_von(item_id: int) -> int | None:
    from app.core.db import SessionLocal
    from app.models import Item

    with SessionLocal() as session:
        return session.get(Item, item_id).storage_id


def test_standard_lager_je_material(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    client.post("/materialien", data={"name": "ABS"})  # 3, a base material without entry
    client.post("/sorten/neu", data={"manufacturer_id": "1", "name": "ABS", "color_name": "Grau", "material_id": "3"})  # 3

    # The setting: folded away under the storages of a location with two of them.
    seite = client.get("/lager", headers=HTML).text
    assert 'id="material-standards-1"' in seite and 'action="/lager/1/material-standards"' in seite
    assert 'name="material_1"' in seite and 'name="material_3"' in seite
    assert 'name="material_2"' not in seite  # a variant follows its base material
    assert 'id="material-standards-2"' not in seite  # no storages at location 2
    assert "Standard-Lager je Material (0 festgelegt)" in seite

    # PLA -> Kiste 2; a storage of another location is ignored.
    antwort = client.post("/lager/1/material-standards", data={"material_1": "2", "material_3": "99"})
    assert antwort.status_code == 303
    seite = client.get("/lager", headers=HTML).text
    assert "Standard-Lager je Material (1 festgelegt)" in seite and "open>" in seite.split('id="material-standards-1"')[1][:20]

    # Moving to the location: the variant PLA Silk+ follows PLA -> Kiste 2.
    client.post("/rollen/4/umlagern", data={"location_id": "1"})
    assert lager_von(4) == 2
    # ABS has no entry -> default storage of the location.
    client.post("/rollen/neu", data={"product_id": "3", "location_id": "2", "supply_type": "spool", "quantity": "1"})  # 5
    client.post("/rollen/5/umlagern", data={"location_id": "1"})
    assert lager_von(5) == 1

    # The page for recording a roll knows the rule for its preselection.
    neu = client.get("/rollen/neu", headers=HTML).text
    assert 'var materialStandards = {"1": {"1": 2}}' in neu
    assert 'var basisJeSorte = {"1": 1, "2": 1, "3": 3}' in neu

    # Inventory: "move here" without a storage takes the material's storage too.
    client.post("/rollen/4/umlagern", data={"location_id": "2"})
    client.post("/inventur/starten", data={"location_id": "2"})
    client.post("/inventur/rolle/4/umlagern", data={"ziel": "1"})
    assert lager_von(4) == 2
    client.post("/inventur/verwerfen")

    # Goods receipt from a connector: before E-291 without any storage.
    positionen_anlegen()
    antwort = client.post(f"{POSITIONEN}/5/uebernehmen", data={"product_id": "1", "location_id": "1", "supply_type": "spool"})
    neue_rolle = int(antwort.headers["location"].split("/rollen/")[1].split("?")[0])
    assert lager_von(neue_rolle) == 2

    # Back to "default storage of the location": the entry goes.
    client.post("/lager/1/material-standards", data={"material_1": "", "material_3": ""})
    assert "Standard-Lager je Material (0 festgelegt)" in client.get("/lager", headers=HTML).text


def test_material_standard_geht_mit_lager_und_material(neue_installation):
    client = neue_installation()
    beispieldaten(client)
    client.post("/lager", data={"location_id": "1", "name": "Kiste 3"})  # 3
    client.post("/materialien", data={"name": "PETG"})  # 3
    client.post("/lager/1/material-standards", data={"material_1": "3", "material_3": "3"})

    # Part of the data backup.
    export = client.get("/einstellungen/export").json()
    assert {(e["material_id"], e["storage_id"]) for e in export["storage_material_defaults"]} == {(1, 3), (3, 3)}

    # Deleting the material or the storage takes its entries along.
    client.post("/materialien/3/loeschen")
    client.post("/lager/3/loeschen")
    from app.core.db import SessionLocal
    from app.models import StorageMaterialDefault

    with SessionLocal() as session:
        assert session.query(StorageMaterialDefault).count() == 0
    # Then PLA falls back to the location's default storage.
    client.post("/rollen/4/umlagern", data={"location_id": "1"})
    assert lager_von(4) == 1
