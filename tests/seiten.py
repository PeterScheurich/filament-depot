"""Inventory of all pages of the app, and the example data they are checked with.

Used by the plain tests (does every page answer?) and by the browser check
(tests/test_seitenpruefung.py). The point of keeping this list in one place:
a rule that applies to "every page" is only checked on every page if every
page is listed here. Both tests therefore fail as soon as the app has a page
that is neither listed in SEITEN nor deliberately excluded in AUSGENOMMEN -
a new page cannot be forgotten (lesson from the review of 2026-11-27, E-213).
"""

from __future__ import annotations

from dataclasses import dataclass

HTML = {"accept": "text/html"}

# Test accounts for the throwaway installation only.
ADMIN = ("admin", "test-kennwort-1")
NEUES_KONTO = ("neu", "vorlaeufig-1")
# An account that may only read (E-259): gets LESER[1] from the admin and
# sets LESER_EIGENES itself on its first login.
LESER = ("leser", "vorlaeufig-2")
LESER_EIGENES = "eigenes-kennwort-2"


@dataclass(frozen=True)
class Seite:
    # Stable name used in the list of known deviations. "seite#zustand":
    # several states of the same page; their findings count as one page.
    name: str
    route: str  # path pattern as declared in the app
    url: str  # concrete address in the example data
    phase: str = "offen"  # "offen": login switched off; otherwise who looks
    # "anonym" | "admin" | "neu" (account that still has to set a password)


# Pages checked while the login is switched off (the default state).
_OFFEN = [
    Seite("bestand", "/", "/?location_id=1"),
    Seite("bestand-zusammenfassung", "/bestand-zusammenfassung", "/bestand-zusammenfassung?location_id=1"),
    Seite(
        "bestand-zusammenfassung#farbe",
        "/bestand-zusammenfassung",
        "/bestand-zusammenfassung?location_id=1&ansicht=farbe",
    ),
    Seite("hilfe", "/hilfe", "/hilfe"),
    Seite("einstellungen", "/einstellungen", "/einstellungen"),
    Seite("einstellungen-stammdaten", "/einstellungen/stammdaten", "/einstellungen/stammdaten"),
    Seite("einstellungen-darstellung", "/einstellungen/darstellung", "/einstellungen/darstellung"),
    Seite("einstellungen-vorbelegung", "/einstellungen/vorbelegung", "/einstellungen/vorbelegung"),
    Seite("farbschema-neu", "/einstellungen/farbschemata/neu", "/einstellungen/farbschemata/neu"),
    Seite("farbschema-neu#dunkel", "/einstellungen/farbschemata/neu", "/einstellungen/farbschemata/neu?vorlage=dunkel"),
    Seite("farbschema-bearbeiten", "/einstellungen/farbschemata/{schema_id}/bearbeiten",
          "/einstellungen/farbschemata/1/bearbeiten"),
    Seite("einstellungen-api-zugang", "/einstellungen/api-zugang", "/einstellungen/api-zugang"),
    Seite("api-token-umbenennen", "/einstellungen/api-zugang/{token_id}/bearbeiten",
          "/einstellungen/api-zugang/1/bearbeiten"),
    Seite("einstellungen-module", "/einstellungen/module", "/einstellungen/module"),
    Seite("einstellungen-module#gespeichert", "/einstellungen/module", "/einstellungen/module?erfolg=1"),
    Seite("einstellungen-nfc-pc-helfer", "/einstellungen/nfc-pc-helfer", "/einstellungen/nfc-pc-helfer"),
    Seite(
        "nfc-pc-helfer-anleitung",
        "/einstellungen/nfc-pc-helfer/anleitung",
        "/einstellungen/nfc-pc-helfer/anleitung",
    ),
    Seite("einstellungen-datensicherung", "/einstellungen/datensicherung", "/einstellungen/datensicherung"),
    Seite(
        "konnektor-bambu",
        "/wareneingang/bambu-bestellmail",
        "/wareneingang/bambu-bestellmail",
    ),
    Seite("posteingang", "/einstellungen/posteingang", "/einstellungen/posteingang"),
    Seite(
        "postfach-bearbeiten",
        "/einstellungen/posteingang/postfaecher/{postfach_id}",
        "/einstellungen/posteingang/postfaecher/1",
    ),
    Seite("mail-abrufen", "/wareneingang/postfach", "/wareneingang/postfach"),
    Seite("mail-regeln", "/einstellungen/posteingang/regeln", "/einstellungen/posteingang/regeln"),
    Seite(
        "mail-regel-bearbeiten",
        "/einstellungen/posteingang/regeln/{regel_id}/bearbeiten",
        "/einstellungen/posteingang/regeln/1/bearbeiten",
    ),
    Seite("standorte", "/standorte", "/standorte"),
    Seite("standort-bearbeiten", "/standorte/{location_id}/bearbeiten", "/standorte/1/bearbeiten"),
    Seite("lager", "/lager", "/lager"),
    Seite("lager-bearbeiten", "/lager/{storage_id}/bearbeiten", "/lager/1/bearbeiten"),
    Seite("materialien", "/materialien", "/materialien"),
    Seite("material-bearbeiten", "/materialien/{material_id}/bearbeiten", "/materialien/1/bearbeiten"),
    Seite("spulentypen", "/spulentypen", "/spulentypen"),
    Seite("spulentyp-bearbeiten", "/spulentypen/{spool_type_id}/bearbeiten", "/spulentypen/1/bearbeiten"),
    Seite("hersteller", "/hersteller", "/hersteller"),
    Seite("hersteller-bearbeiten", "/hersteller/{manufacturer_id}/bearbeiten", "/hersteller/1/bearbeiten"),
    Seite(
        "hersteller-bearbeiten#fehler",
        "/hersteller/{manufacturer_id}/bearbeiten",
        "/hersteller/1/bearbeiten?fehler=Der%20Name%20darf%20nicht%20leer%20sein.",
    ),
    Seite("sorten", "/sorten", "/sorten"),
    Seite("sorte-neu", "/sorten/neu", "/sorten/neu"),
    Seite("sorte-bearbeiten", "/sorten/{product_id}/bearbeiten", "/sorten/1/bearbeiten"),
    Seite("sorte", "/sorten/{product_id}", "/sorten/1"),
    Seite("rolle-neu", "/rollen/neu", "/rollen/neu"),
    Seite("rolle-neu#vorbelegt", "/rollen/neu", "/rollen/neu?product_id=1&location_id=1"),
    Seite("rollen-erfasst", "/rollen/erfasst", "/rollen/erfasst?ids=1,2,3"),
    Seite("rollen", "/rollen", "/rollen"),
    Seite("rollen#gefiltert", "/rollen", "/rollen?material=1&verbraucht=1"),
    Seite("wareneingang", "/wareneingang", "/wareneingang"),
    Seite("positionen", "/wareneingang/positionen", "/wareneingang/positionen"),
    Seite("rolle#verpackt", "/rollen/{item_id}", "/rollen/3"),
    Seite("rolle#in-nutzung", "/rollen/{item_id}", "/rollen/2"),
    Seite("rolle#verbraucht", "/rollen/{item_id}", "/rollen/1"),
    # Inventory check (E-275): no check running yet.
    Seite("inventur", "/inventur", "/inventur"),
    Seite("etiketten", "/etiketten", "/etiketten"),
    Seite("tags-umschreiben", "/tags/umschreiben", "/tags/umschreiben"),
    # Only the "catalogue is being loaded" state: the tests run without
    # internet, the catalogue itself (SpoolmanDB) is never fetched.
    Seite("katalog#laden", "/katalog", "/katalog"),
    Seite("anmeldung#aus", "/einstellungen/anmeldung", "/einstellungen/anmeldung"),
    # Not a route of its own: the error page every missing address ends on.
    Seite("fehlerseite", "(Fehlerseite)", "/rollen/99999"),
]

# Pages that only exist or look different once the login is switched on.
_MIT_ANMELDUNG = [
    Seite("anmelden", "/anmelden", "/anmelden", "anonym"),
    Seite("passwort-setzen", "/passwort-setzen", "/passwort-setzen", "neu"),
    Seite("anmeldung#an", "/einstellungen/anmeldung", "/einstellungen/anmeldung", "admin"),
    Seite("benutzer", "/einstellungen/benutzer", "/einstellungen/benutzer", "admin"),
    Seite(
        "benutzer-bearbeiten",
        "/einstellungen/benutzer/{user_id}/bearbeiten",
        "/einstellungen/benutzer/2/bearbeiten",
        "admin",
    ),
    Seite("sitzungen", "/einstellungen/sitzungen", "/einstellungen/sitzungen", "admin"),
    Seite("rolle#ohne-anmeldung", "/rollen/{item_id}", "/rollen/3", "anonym"),
    # Locked instead of hidden (E-259): what an account that may only read
    # sees - locked buttons, fields, links into forms and tiles, and the
    # same page an admin uses, locked for everybody else.
    Seite("rolle#nur-lesen", "/rollen/{item_id}", "/rollen/3", "leser"),
    Seite("sorten#nur-lesen", "/sorten", "/sorten", "leser"),
    Seite("wareneingang#nur-lesen", "/wareneingang", "/wareneingang", "leser"),
    Seite("anmeldung#nur-lesen", "/einstellungen/anmeldung", "/einstellungen/anmeldung", "leser"),
    Seite("einstellungen-module#nur-lesen", "/einstellungen/module", "/einstellungen/module", "leser"),
    Seite("lager#nur-lesen", "/lager", "/lager", "leser"),
    # Checked last, after the catalogue module has been switched off: what
    # every address of a module answers while the module is off (E-214).
    Seite("fehlerseite#modul-ausgeschaltet", "(Fehlerseite)", "/katalog", "katalog-aus"),
    # Pages of the core that offer something from the catalogue must work
    # without it - including their scripts (E-220).
    Seite(
        "material-bearbeiten#katalog-aus",
        "/materialien/{material_id}/bearbeiten",
        "/materialien/1/bearbeiten",
        "katalog-aus",
    ),
    Seite("sorte-neu#katalog-aus", "/sorten/neu", "/sorten/neu", "katalog-aus"),
    Seite("hersteller#katalog-aus", "/hersteller", "/hersteller", "katalog-aus"),
    # The offer to switch the catalog on, in place of its suggestions (E-270).
    Seite("materialien#katalog-aus", "/materialien", "/materialien", "katalog-aus"),
    # A running inventory check (E-275): its page, and a roll page that counts.
    Seite("inventur#laeuft", "/inventur", "/inventur", "inventur"),
    Seite("rolle#inventur", "/rollen/{item_id}", "/rollen/3", "inventur"),
]

# Pages already converted to the text files (E-221), looked at in English:
# other word lengths must not break the layout, and <html lang> must fit.
_ENGLISCH = [
    Seite("einstellungen-module#englisch", "/einstellungen/module", "/einstellungen/module", "englisch"),
    Seite("einstellungen-darstellung#englisch", "/einstellungen/darstellung", "/einstellungen/darstellung", "englisch"),
    Seite("bestand#englisch", "/", "/?location_id=1", "englisch"),
    Seite(
        "bestand-zusammenfassung#englisch",
        "/bestand-zusammenfassung",
        "/bestand-zusammenfassung?location_id=1",
        "englisch",
    ),
    Seite("fehlerseite#englisch", "(Fehlerseite)", "/rollen/99999", "englisch"),
    Seite("sorten#englisch", "/sorten", "/sorten", "englisch"),
    Seite("sorte-neu#englisch", "/sorten/neu", "/sorten/neu", "englisch"),
    Seite("sorte-bearbeiten#englisch", "/sorten/{product_id}/bearbeiten", "/sorten/1/bearbeiten", "englisch"),
    Seite("sorte#englisch", "/sorten/{product_id}", "/sorten/1", "englisch"),
    Seite("rolle-neu#englisch", "/rollen/neu", "/rollen/neu", "englisch"),
    Seite("rollen-erfasst#englisch", "/rollen/erfasst", "/rollen/erfasst?ids=1,2,3", "englisch"),
    Seite("rollen#englisch", "/rollen", "/rollen", "englisch"),
    Seite("wareneingang#englisch", "/wareneingang", "/wareneingang", "englisch"),
    Seite("positionen#englisch", "/wareneingang/positionen", "/wareneingang/positionen", "englisch"),
    Seite("rolle#englisch", "/rollen/{item_id}", "/rollen/3", "englisch"),
    Seite("standorte#englisch", "/standorte", "/standorte", "englisch"),
    Seite("lager#englisch", "/lager", "/lager", "englisch"),
    Seite("materialien#englisch", "/materialien", "/materialien", "englisch"),
    Seite(
        "material-bearbeiten#englisch",
        "/materialien/{material_id}/bearbeiten",
        "/materialien/1/bearbeiten",
        "englisch",
    ),
    Seite("spulentypen#englisch", "/spulentypen", "/spulentypen", "englisch"),
    Seite(
        "spulentyp-bearbeiten#englisch",
        "/spulentypen/{spool_type_id}/bearbeiten",
        "/spulentypen/1/bearbeiten",
        "englisch",
    ),
    Seite("hersteller#englisch", "/hersteller", "/hersteller", "englisch"),
    Seite(
        "hersteller-bearbeiten#englisch",
        "/hersteller/{manufacturer_id}/bearbeiten",
        "/hersteller/1/bearbeiten",
        "englisch",
    ),
    Seite("standort-bearbeiten#englisch", "/standorte/{location_id}/bearbeiten", "/standorte/1/bearbeiten", "englisch"),
    Seite("lager-bearbeiten#englisch", "/lager/{storage_id}/bearbeiten", "/lager/1/bearbeiten", "englisch"),
    Seite("hilfe#englisch", "/hilfe", "/hilfe", "englisch"),
    Seite("hilfe-kapitel#englisch", "/hilfe/{name}", "/hilfe/ueberblick", "englisch"),
    Seite("einstellungen#englisch", "/einstellungen", "/einstellungen", "englisch"),
    Seite("einstellungen-stammdaten#englisch", "/einstellungen/stammdaten", "/einstellungen/stammdaten", "englisch"),
    Seite(
        "einstellungen-datensicherung#englisch",
        "/einstellungen/datensicherung",
        "/einstellungen/datensicherung",
        "englisch",
    ),
    Seite(
        "einstellungen-nfc-pc-helfer#englisch",
        "/einstellungen/nfc-pc-helfer",
        "/einstellungen/nfc-pc-helfer",
        "englisch",
    ),
    Seite("etiketten#englisch", "/etiketten", "/etiketten", "englisch"),
    Seite("katalog#englisch", "/katalog", "/katalog", "englisch"),
    Seite("mail-abrufen#englisch", "/wareneingang/postfach", "/wareneingang/postfach", "englisch"),
    Seite("posteingang#englisch", "/einstellungen/posteingang", "/einstellungen/posteingang", "englisch"),
    Seite(
        "postfach-bearbeiten#englisch",
        "/einstellungen/posteingang/postfaecher/{postfach_id}",
        "/einstellungen/posteingang/postfaecher/1",
        "englisch",
    ),
    Seite(
        "mail-regeln#englisch", "/einstellungen/posteingang/regeln", "/einstellungen/posteingang/regeln", "englisch"
    ),
    Seite(
        "mail-regel-bearbeiten#englisch",
        "/einstellungen/posteingang/regeln/{regel_id}/bearbeiten",
        "/einstellungen/posteingang/regeln/1/bearbeiten",
        "englisch",
    ),
    Seite(
        "konnektor-bambu#englisch",
        "/wareneingang/bambu-bestellmail",
        "/wareneingang/bambu-bestellmail",
        "englisch",
    ),
    Seite("anmeldung#englisch", "/einstellungen/anmeldung", "/einstellungen/anmeldung", "englisch"),
]

# Help chapters are files; their addresses are read from the app at run time.
HILFE_ROUTE = "/hilfe/{name}"

# GET routes that deliver a page fragment or a file, not a page of their own.
AUSGENOMMEN = {
    "/materialien/katalog-vorschlaege": "Seitenteil, wird in /materialien nachgeladen; braucht den Katalog aus dem Internet",
    "/hersteller/katalog-vorschlaege": "Seitenteil, wird in /hersteller nachgeladen; braucht den Katalog aus dem Internet",
}


def alle_seiten(hilfe_kapitel: list[str]) -> list[Seite]:
    hilfe = [Seite(f"hilfe-kapitel#{name}", HILFE_ROUTE, f"/hilfe/{name}") for name in hilfe_kapitel]
    return _OFFEN + hilfe + _ENGLISCH + _MIT_ANMELDUNG


def html_routen(app) -> set[str]:
    """Path patterns of all GET routes of the app that deliver an HTML page."""
    from fastapi.responses import HTMLResponse
    from fastapi.routing import APIRoute

    routen = set()
    for route in app.routes:
        if not isinstance(route, APIRoute) or "GET" not in route.methods:
            continue
        # /katalog declares no response class but returns a page.
        if route.response_class is HTMLResponse or route.path == "/katalog":
            routen.add(route.path)
    return routen


def nicht_erfasste_routen(app, seiten: list[Seite]) -> list[str]:
    erfasst = {seite.route for seite in seiten} | set(AUSGENOMMEN)
    return sorted(html_routen(app) - erfasst)


def beispieldaten(client) -> None:
    """Fill a fresh installation with one of everything.

    `client` is a TestClient or an httpx.Client - both post forms the same
    way. The ids used in SEITEN rely on the order here (fresh database,
    counting from 1)."""

    def post(adresse: str, /, **felder) -> None:
        antwort = client.post(adresse, data=felder)
        assert antwort.status_code in (200, 303), f"{adresse}: {antwort.status_code} {antwort.text[:200]}"
        ziel = antwort.headers.get("location", "")
        assert "fehler=" not in ziel, f"{adresse}: {ziel}"

    post("/standorte", name="Werkstatt")  # 1
    post("/standorte", name="Keller")  # 2
    post("/lager/1/funktion", aktiv="on")
    post("/lager", location_id="1", name="Kiste 1")  # 1
    post("/lager", location_id="1", name="Kiste 2")  # 2
    post("/hersteller", name="Testhersteller")  # 1
    post("/materialien", name="PLA")  # 1
    post("/materialien", name="PLA Silk+", base_material_id="1")  # 2
    post("/spulentypen", label="Kunststoff grau", empty_weight_g="250")  # 1
    post(
        "/sorten/neu",  # 1
        manufacturer_id="1",
        name="PLA Basic",
        color_name="Signalrot",
        color_hex="#c1121f",
        color_hex_bestaetigt="on",
        material_id="1",
        spool_type_id="1",
        description="Beispielsorte für die Tests.",
    )
    post("/sorten/neu", manufacturer_id="1", name="PLA Silk+", color_name="Regenbogen", material_id="2", mehrfarbig="on")  # 2
    post("/sorten/1/links", label="Shop", url="https://example.com/pla-basic")
    # Three rolls of sort 1: afterwards one consumed, one in use, one packed.
    post("/rollen/neu", product_id="1", location_id="1", storage_id="1", supply_type="spool", quantity="3")
    post("/rollen/neu", product_id="2", location_id="2", supply_type="refill", quantity="1")  # 4
    post("/rollen/1/auspacken")
    post("/rollen/1/verbraucht")
    post("/rollen/2/auspacken")
    post("/rollen/2/restmenge", remaining_amount="640", remaining_unit="g")
    post("/rollen/3/tag-schreiben", vorhandene_id="testtag01")
    # Below minimum stock at location 1 (2 rolls left, minimum 5).
    post("/bestand/einstellung", product_id="1", location_id="1", minimum_stock="5", reorder_quantity="2")
    # Mail inbox (off on a fresh installation): one mailbox with one rule.
    # Nothing is ever fetched.
    module_schalten(client)
    post(
        "/einstellungen/posteingang/postfaecher",
        bezeichnung="Testpostfach",
        imap_host="imap.invalid",
        benutzername="niemand@example.invalid",
        kennwort="kein-echtes-kennwort",
    )
    post(
        "/einstellungen/posteingang/regeln",
        mailbox_id="1",
        bezeichnung="Bestellungen",
        absender_enthaelt="shop@example.invalid",
        zeitraum_tage="30",
        connectors="bambu_bestellmail",
    )
    # Connectors: an order read in, its positions still open.
    bestellmail_hochladen(client)
    # An own colour scheme (E-282): every page carries its rule in the head.
    post("/einstellungen/farbschemata", name="Werkstatt dunkel", bg="#1e2a24", text="#eaf2ec", akzent="#e0a030")  # 1
    # An API token (E-286), so the page shows its list.
    post("/einstellungen/api-zugang", label="Home Assistant")  # 1


# An order mail made up for the tests, in the shape the Bambu Lab connector
# reads: order number, date, and two positions - one of a sort that the
# example data cannot match (manufacturer "Bambu Lab" is not there).
BESTELLNUMMER = "DE123456789012345678"
BESTELLMAIL = (
    "From: shop@example.invalid\r\n"
    "To: niemand@example.invalid\r\n"
    "Subject: Ihre Bestellung wurde versandt\r\n"
    "Date: Thu, 12 Nov 2026 09:30:00 +0100\r\n"
    "MIME-Version: 1.0\r\n"
    'Content-Type: text/html; charset="utf-8"\r\n'
    "Content-Transfer-Encoding: 8bit\r\n"
    "\r\n"
    f"<html><body><p>Bestellung {BESTELLNUMMER}</p>"
    '<span style="font-weight:700">PLA Basic × 2</span><br><br>'
    '<span style="color:#777">Jadeweiß (10100) / Nachfüllung / 1 kg</span>'
    '<span style="font-weight:700">PETG HF × 1</span><br><br>'
    '<span style="color:#777">Schwarz (33102) / Mit Spule / 1 kg</span>'
    "</body></html>\r\n"
).encode("utf-8")


def bestellmail_hochladen(client) -> None:
    """Read the made-up order mail in: two open positions (ids 1 and 2)."""
    antwort = client.post(
        "/wareneingang/bambu-bestellmail/hochladen",
        files={"datei": ("bestellung.eml", BESTELLMAIL, "message/rfc822")},
    )
    assert antwort.status_code == 303, antwort.text[:200]
    assert antwort.headers["location"].startswith("/wareneingang/positionen?erfolg="), antwort.headers["location"]


# Modules that are switched on the module page (all but the login, which
# has its own set-up page). A test compares this with the app's own list.
SCHALTBARE_MODULE = ("nfc", "etikettendruck", "katalog", "konnektoren", "mail_posteingang", "inventur")


def module_schalten(client, aus: tuple[str, ...] = ()) -> None:
    """Save the module page: everything on, except the modules in `aus`."""
    antwort = client.post(
        "/einstellungen/module",
        data={f"modul_{key}": "on" for key in SCHALTBARE_MODULE if key not in aus},
    )
    assert antwort.status_code == 303, antwort.text[:200]


def anmeldung_einrichten(client) -> None:
    """Switch the login on, with an admin and one account that still has
    to set its own password. Leaves the client logged in as admin."""
    antwort = client.post(
        "/einstellungen/anmeldung/aktivieren",
        data={"username": ADMIN[0], "password": ADMIN[1], "passwort_wiederholen": ADMIN[1]},
    )
    assert antwort.status_code == 303 and "fehler=" not in antwort.headers["location"]
    anmelden(client, ADMIN)
    antwort = client.post(
        "/einstellungen/benutzer",
        data={"username": NEUES_KONTO[0], "password": NEUES_KONTO[1], "rolle": "standard"},
    )
    assert antwort.status_code == 303 and "fehler=" not in antwort.headers["location"]


def nur_lesen_konto(admin, client) -> None:
    """Create the account LESER as `admin` and log `client` in with it,
    with its own password set - ready to look at pages."""
    antwort = admin.post(
        "/einstellungen/benutzer", data={"username": LESER[0], "password": LESER[1], "rolle": "nur_lesen"}
    )
    assert antwort.status_code == 303 and "fehler=" not in antwort.headers["location"]
    anmelden(client, LESER)
    antwort = client.post(
        "/passwort-setzen", data={"neues_passwort": LESER_EIGENES, "passwort_wiederholen": LESER_EIGENES}
    )
    assert antwort.status_code == 303, antwort.text[:200]


def anmelden(client, konto: tuple[str, str]) -> None:
    antwort = client.post("/anmelden", data={"username": konto[0], "password": konto[1]})
    assert antwort.status_code == 303, antwort.text[:200]
