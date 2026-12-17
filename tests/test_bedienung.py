"""Operating the app in a real browser: what a script of a page does.

The plain tests (TestClient) see what the server answers, the page check
(test_seitenpruefung) measures how a page looks. Neither notices when a
script of a page lets something happen that the person in front of it did
not ask for. Such cases are played through here, one test per case, each
on a server of its own.
"""

from __future__ import annotations

import re

import httpx
import pytest

from seiten import HTML, LESER, LESER_EIGENES, anmeldung_einrichten, beispieldaten

pytest.importorskip("playwright.sync_api", reason="Playwright fehlt: pip install -r requirements-dev.txt")


def offene_etiketten(client: httpx.Client) -> list[int]:
    """Numbers of the rolls whose label is still open, as the server sees it."""
    seite = client.get("/etiketten?eingestellt=1&ohne_etikett=1", headers=HTML).text
    return sorted(int(n) for n in re.findall(r'name="item_ids" value="(\d+)"', seite))


def test_etiketten_nur_angezeigte_zeilen_zaehlen(frische_app, browser):
    """E-241, found by Peter on 2026-11-28: the list was narrowed down by
    the search to the labels he wanted to print, "mark as printed" then
    marked ALL labels - the rows hidden by the search were still ticked."""
    with httpx.Client(base_url=frische_app) as client:
        beispieldaten(client)
        # Rolls 2 and 3 lie in "Werkstatt", roll 4 in "Keller"; 1 is used up.
        assert offene_etiketten(client) == [2, 3, 4]

        page = browser.new_page()
        fehler: list[str] = []
        page.on("pageerror", lambda meldung: fehler.append(str(meldung)))
        page.goto(frische_app + "/etiketten")
        stand = page.locator("#auswahl-stand")
        gesendet = "() => new FormData(document.getElementById('etiketten-form')).getAll('item_ids')"
        assert stand.inner_text().startswith("3 von 3 angezeigten Etiketten ausgewählt")
        assert page.evaluate(gesendet) == ["2", "3", "4"]

        # Narrow the list down: what the buttons act on follows what is shown.
        page.fill("#etiketten-suche", "Keller")
        assert page.locator("#etiketten-form tbody tr:visible").count() == 1
        assert stand.inner_text().startswith("1 von 1 angezeigten")
        assert page.evaluate(gesendet) == ["4"]  # the same for both exports and for marking

        # "Deselect all" also only touches the rows shown ...
        page.click("#alle-abwaehlen")
        assert stand.inner_text().startswith("0 von 1")
        # ... and with nothing selected the buttons are greyed out.
        assert page.locator(".braucht-auswahl:disabled").count() == 3
        page.fill("#etiketten-suche", "")
        assert stand.inner_text().startswith("2 von 3")
        assert page.evaluate(gesendet) == ["2", "3"]
        assert page.locator(".braucht-auswahl:disabled").count() == 0

        # Peter's case: narrowed down, selected, marked as printed.
        page.fill("#etiketten-suche", "Keller")
        page.click("#alle-auswaehlen")
        assert stand.inner_text().startswith("1 von 1")
        page.click('button[formaction="/etiketten/als-gedruckt"]')
        page.wait_for_url(frische_app + "/etiketten")
        # Only the label that was shown is done; the two hidden ones stay open.
        assert offene_etiketten(client) == [2, 3]

        # "Select all" / "Deselect all" on the full list.
        page.click("#alle-abwaehlen")
        assert stand.inner_text().startswith("0 von 2")
        page.click("#alle-auswaehlen")
        assert stand.inner_text().startswith("2 von 2")
        assert not fehler, fehler
        page.close()


def test_textsuche_in_sorten_und_rollen(frische_app, browser):
    """E-294: the sort list got the text search of the roll list - one
    shared script for both (and the label list above). Several words in
    any order; Enter opens the only row left."""
    with httpx.Client(base_url=frische_app) as client:
        beispieldaten(client)
        page = browser.new_page()
        fehler: list[str] = []
        page.on("pageerror", lambda meldung: fehler.append(str(meldung)))

        page.goto(frische_app + "/sorten")
        zeilen = page.locator("#sorten-tabelle tbody tr:visible")
        assert zeilen.count() == 2
        page.fill("#sorten-suche", "regen silk")  # order and case do not matter
        assert zeilen.count() == 1 and "Regenbogen" in zeilen.first.inner_text()
        assert page.locator("#sorten-kein-treffer").is_hidden()
        page.fill("#sorten-suche", "PETG")
        assert zeilen.count() == 0 and page.locator("#sorten-kein-treffer").is_visible()
        page.fill("#sorten-suche", "signalrot")
        page.press("#sorten-suche", "Enter")
        page.wait_for_url(frische_app + "/sorten/1")

        # The roll list works as before with the shared script.
        page.goto(frische_app + "/rollen")
        page.fill("#rollen-suche", "Regenbogen")
        assert page.locator("#rollen-tabelle tbody tr:visible").count() == 1
        page.press("#rollen-suche", "Enter")
        page.wait_for_url(re.compile(r"/rollen/4(\?|$)"))
        assert not fehler, fehler
        page.close()


def test_filter_wirken_sofort_und_die_tastatur_behaelt_ihren_platz(frische_app, browser):
    """E-246: narrowing down what is shown needs no button. Choosing in a
    filter reloads the page with that choice - and afterwards the focus is
    on the same control again, so the list can be stepped through with the
    keyboard."""
    with httpx.Client(base_url=frische_app) as client:
        beispieldaten(client)
        page = browser.new_page()
        fehler: list[str] = []
        page.on("pageerror", lambda meldung: fehler.append(str(meldung)))

        def fokus() -> str:
            return page.evaluate("() => document.activeElement.name || document.activeElement.tagName")

        # Stock: the three filters act without a button ...
        page.goto(frische_app + "/")
        assert page.locator('form.filter-bar button[type="submit"]:visible').count() == 0
        material = page.locator('form.filter-bar select[name="material"]')
        assert "filter-sofort-hinweis" in material.get_attribute("aria-describedby")
        wert = material.locator("option").nth(1).get_attribute("value")
        with page.expect_navigation():
            material.select_option(wert)
        assert "material=" in page.url
        assert page.locator('form.filter-bar select[name="material"]').input_value() == wert
        # ... the focus is back on the filter that was used ...
        assert fokus() == "material"
        # ... and the keyboard alone is enough: one key, the next choice.
        with page.expect_navigation():
            page.keyboard.press("ArrowUp")
        assert page.locator('form.filter-bar select[name="material"]').input_value() == ""
        assert fokus() == "material"
        # The location keeps the other filters and gets the focus back, too.
        with page.expect_navigation():
            page.locator("#standort-auswahl").select_option(label="Keller")
        assert "location_id=2" in page.url and fokus() == "location_id"

        # Page of a filament: the rolls are narrowed down to a location at
        # once, and the page stays where it was scrolled to.
        page.goto(frische_app + "/sorten/1")
        standort = page.locator('form.filter-bar select[name="location_id"]')
        standort.scroll_into_view_if_needed()
        vorher = page.evaluate("() => window.scrollY")
        with page.expect_navigation():
            standort.select_option(label="Keller")
        assert "location_id=2" in page.url and fokus() == "location_id"
        assert abs(page.evaluate("() => window.scrollY") - vorher) <= 2

        # Rolls and labels use the same building block.
        page.goto(frische_app + "/rollen")
        with page.expect_navigation():
            page.locator('input[name="verbraucht"]').check()
        assert "verbraucht=1" in page.url and fokus() == "verbraucht"
        page.goto(frische_app + "/etiketten")
        with page.expect_navigation():
            page.locator('input[name="ohne_tag"]').click()  # whichever way it was set before
        assert "eingestellt=1" in page.url and fokus() == "ohne_tag"

        # The catalog searches a foreign source: several choices, then the button.
        page.goto(frische_app + "/katalog")
        assert page.locator("form[data-sofort]").count() == 0
        assert not fehler, fehler
        page.close()


def test_rueckfrage_vor_nicht_umkehrbarem(frische_app, browser):
    """E-248: what cannot be undone asks first. A no leaves everything as
    it was, a yes does it - and the Enter key never gets as far as the
    question."""
    with httpx.Client(base_url=frische_app) as client:
        beispieldaten(client)
        page = browser.new_page()
        fehler: list[str] = []
        fragen: list[str] = []
        antwort = {"ja": False}
        page.on("pageerror", lambda meldung: fehler.append(str(meldung)))

        def beantworten(dialog) -> None:
            fragen.append(dialog.message)
            dialog.accept() if antwort["ja"] else dialog.dismiss()

        page.on("dialog", beantworten)

        # Roll 2 is in use. "No" keeps it that way ...
        page.goto(frische_app + "/rollen/2")
        melden = page.locator('form[action="/rollen/2/verbraucht"] button')
        melden.click()
        assert fragen == ["Rolle #2 als verbraucht melden? Das lässt sich nicht rückgängig machen."]
        assert melden.count() == 1 and "/rollen/2" in page.url
        assert "in Nutzung" in client.get("/rollen/2", headers=HTML).text
        # ... the keyboard reaches the question the same way ...
        melden.focus()
        page.keyboard.press("Enter")
        assert len(fragen) == 2
        # ... and "yes" reports it.
        antwort["ja"] = True
        with page.expect_navigation():
            melden.click()
        assert len(fragen) == 3 and melden.count() == 0

        # A link of a filament: no - still there; yes - gone.
        page.goto(frische_app + "/sorten/1?links_offen=1")
        loeschen = page.locator('form[action="/sorten/1/links/1/loeschen"] button')
        antwort["ja"] = False
        loeschen.click()
        assert fragen[-1] == "„Shop“ wirklich löschen?" and loeschen.count() == 1
        antwort["ja"] = True
        with page.expect_navigation():
            loeschen.click()
        assert loeschen.count() == 0
        assert not fehler, fehler
        page.close()


def test_darstellung_wirkt_sofort_vorbelegung_braucht_den_knopf(frische_app, browser):
    """E-281 (replaces E-150/E-247 for the appearance): what only changes
    the look of this device acts at once, without a button - the language
    loads the page again, with the focus back on its field. The default
    location is a preset for recording data and keeps the save bar, which
    stays in view (E-247, found by Peter on 2026-11-28, O-81)."""
    with httpx.Client(base_url=frische_app) as client:
        beispieldaten(client)
        im_bild = """(id) => {
            const r = document.querySelector(id).getBoundingClientRect();
            return r.top >= 0 && r.bottom <= window.innerHeight + 1 && r.width > 0;
        }"""
        for breite, hoehe in ((1280, 950), (375, 812)):
            page = browser.new_page(viewport={"width": breite, "height": hoehe})
            fehler: list[str] = []
            page.on("pageerror", lambda meldung: fehler.append(str(meldung)))
            page.goto(frische_app + "/einstellungen/geraet")  # the former address leads here
            assert page.url.endswith("/einstellungen/darstellung")
            assert page.locator("button").filter(has_text="Speichern").count() == 0

            # choosing acts at once and is kept
            page.select_option("#theme-select", "dunkel-kontrast")
            assert page.evaluate("() => document.documentElement.dataset.theme") == "dunkel-kontrast"
            page.select_option("#font-size-select", "gross")
            assert page.evaluate("() => document.documentElement.dataset.schriftgroesse") == "gross"
            assert page.locator("#darstellung-status").inner_text() == "Übernommen – gilt ab sofort auf diesem Gerät."
            page.goto(frische_app + "/rollen")
            assert page.evaluate("() => document.documentElement.dataset.theme") == "dunkel-kontrast"
            page.goto(frische_app + "/einstellungen/darstellung")
            assert page.locator("#theme-select").input_value() == "dunkel-kontrast"
            page.select_option("#theme-select", "automatisch")
            assert page.evaluate("() => document.documentElement.dataset.theme") is None

            # the language: the page comes again in it, the focus stays on the field
            with page.expect_navigation():
                page.select_option("#sprache-select", "en")
            assert page.locator("h1").inner_text() == "Display"
            assert page.evaluate("() => document.activeElement.id") == "sprache-select"
            assert any(c["name"] == "sprache" and c["value"] == "en" for c in page.context.cookies())
            page.context.clear_cookies()

            # the default location: the button saves, and is in view
            page.goto(frische_app + "/einstellungen/vorbelegung")
            assert page.evaluate(im_bild, ".speichern-leiste button"), (breite, hoehe)
            status = page.locator(".speichern-leiste [role=status]")
            assert status.inner_text() == ""
            page.select_option("#standard-standort-select", "1")
            assert status.inner_text() == "Noch nicht gespeichert."
            assert page.evaluate("() => localStorage.getItem('standardStandort')") is None
            page.click(".speichern-leiste button")
            assert status.inner_text() == "Gespeichert – gilt ab sofort auf diesem Gerät."
            assert page.evaluate("() => localStorage.getItem('standardStandort')") == "1"
            assert "ungespeichert" not in page.locator(".speichern-leiste").get_attribute("class")
            assert page.url.endswith("/einstellungen/vorbelegung")  # nothing was sent
            assert not fehler, fehler
            page.close()

        # The module page uses the same bar: a switch changed, the bar says so.
        page = browser.new_page(viewport={"width": 1280, "height": 950})
        page.goto(frische_app + "/einstellungen/module")
        assert page.evaluate(im_bild, ".speichern-leiste button")
        assert page.locator(".speichern-leiste [role=status]").inner_text() == ""
        page.locator('form input[type="checkbox"]').first.click()
        assert page.locator(".speichern-leiste [role=status]").inner_text() == "Noch nicht gespeichert."
        assert page.evaluate(im_bild, ".speichern-leiste [role=status]")
        page.close()


def test_nur_lesen_ist_gesperrt_statt_ausgeblendet(frische_app, browser):
    """E-259: an account that may only read saw every button and landed on
    "Nicht erlaubt" when using one. Now everything that changes something
    stays visible and is locked, the reason stands at the top of the page -
    decided in one place (base.html), by the kind of the control."""
    with httpx.Client(base_url=frische_app) as admin:
        beispieldaten(admin)
        anmeldung_einrichten(admin)
        admin.post("/einstellungen/benutzer", data={"username": LESER[0], "password": LESER[1], "rolle": "nur_lesen"})

        page = browser.new_page()
        fehler: list[str] = []
        page.on("pageerror", lambda meldung: fehler.append(str(meldung)))
        grund = page.locator("#sperr-grund-konto")
        offen = (
            # The USB helper's restart button starts a program on this PC and
            # changes no data - open for reading too, and hidden until needed.
            "main button:not(:disabled):not(.knopf-als-link):not(#usb-helfer-neustart-knopf), main select:not(:disabled), "
            "main input:not(:disabled):not([type=hidden]), main textarea:not(:disabled)"
        )

        # Logging in and setting the own password stay open - nothing locked, no reason shown.
        page.goto(frische_app + "/anmelden")
        page.fill('input[name="username"]', LESER[0])
        page.fill('input[name="password"]', LESER[1])
        page.click('main button[type="submit"]')
        page.wait_for_url("**/passwort-setzen")
        assert page.locator("main :disabled").count() == 0 and grund.is_hidden()
        page.fill('input[name="neues_passwort"]', LESER_EIGENES)
        page.fill('input[name="passwort_wiederholen"]', LESER_EIGENES)
        with page.expect_navigation():
            page.click('main button[type="submit"]')

        # The roll page: every action is there and locked, the reason is shown and named.
        page.goto(frische_app + "/rollen/3")
        assert grund.is_visible() and grund.inner_text().startswith("Dieses Konto darf nur lesen")
        assert page.locator(offen).count() == 0
        for aktion in ("umlagern", "lieferform", "restmenge", "auspacken", "loeschen"):
            knopf = page.locator(f'form[action="/rollen/3/{aktion}"] button')
            assert knopf.is_disabled() and "sperr-grund-konto" in knopf.get_attribute("aria-describedby"), aktion
        assert page.locator("#tag-schreiben-knopf").is_disabled()  # changes by script (data-aendern)
        # locked is told apart by its form, and stays readable (no half opacity)
        stil = page.evaluate(
            """() => { const s = getComputedStyle(document.querySelector('form[action="/rollen/3/umlagern"] button'));
                       return [s.borderTopStyle, s.opacity, s.backgroundColor]; }"""
        )
        assert stil == ["dashed", "1", "rgba(0, 0, 0, 0)"], stil
        # signing out is not locked
        assert page.locator('header form[action="/abmelden"] button').is_enabled()

        # Links into a form lead nowhere and are no stop for the keyboard.
        page.goto(frische_app + "/sorten")
        assert page.locator('main a[href*="/neu"], main a[href$="/bearbeiten"]').count() == 0
        gesperrte = page.locator('main a.gesperrt[aria-disabled="true"]:not([href])')
        assert gesperrte.count() >= 2 and "Neue Sorte" in gesperrte.all_inner_texts()
        page.goto(frische_app + "/sorten/1")
        assert page.locator('main a[aria-label^="Link"][aria-label$="bearbeiten"]').get_attribute("href") is None
        assert page.locator("main a[href^='/rollen/']").count() >= 1  # looking at a roll stays a link

        # A form that also only reads keeps what it needs: exports work,
        # marking stays locked - also after the page's own script has
        # switched the buttons on again.
        page.goto(frische_app + "/etiketten")
        page.click("#alle-abwaehlen")
        page.click("#alle-auswaehlen")
        assert page.locator('button[formaction="/etiketten/export.csv"]').is_enabled()
        assert page.locator('button[formaction="/etiketten/export.xlsx"]').is_enabled()
        assert page.locator('button[formaction="/etiketten/als-gedruckt"]').is_disabled()
        assert page.locator('input[name="item_ids"]:not(:disabled)').count() == 3

        # Settings of this device are not data of the installation - open;
        # the own colour schemes are (E-282), so deleting one is locked.
        page.goto(frische_app + "/einstellungen/darstellung")
        assert page.locator("#theme-select").is_enabled() and page.locator("#sprache-select").is_enabled()
        assert page.locator('form[action$="/loeschen"] button').is_disabled() and grund.is_visible()
        page.goto(frische_app + "/einstellungen/vorbelegung")
        assert grund.is_hidden() and page.locator(".speichern-leiste button").is_enabled()
        assert not fehler, fehler
        page.close()

        # An admin on the same pages: nothing locked, no reason.
        kontext = browser.new_context()
        kontext.add_cookies([{"name": c.name, "value": c.value, "url": frische_app} for c in admin.cookies.jar])
        page = kontext.new_page()
        page.goto(frische_app + "/rollen/3")
        assert page.locator("#sperr-grund-konto").count() == 0
        assert page.locator('form[action="/rollen/3/umlagern"] button').is_enabled()
        page.goto(frische_app + "/sorten")
        assert page.locator("main a.gesperrt").count() == 0
        kontext.close()


def test_zurueck_fuehrt_dorthin_woher_man_kam(frische_app, browser):
    """E-262: the link at the top leads to where one came from - with the
    filters that were set there - and one fixed level up when the page was
    opened directly. Using a button of the page or the link itself must
    not turn it around."""
    with httpx.Client(base_url=frische_app) as client:
        beispieldaten(client)
        page = browser.new_page()
        fehler: list[str] = []
        page.on("pageerror", lambda meldung: fehler.append(str(meldung)))
        zurueck = page.locator(".zurueck-link a")

        def ziel() -> tuple[str, str]:
            return zurueck.inner_text(), zurueck.get_attribute("href")

        # Opened directly: the fixed level above.
        page.goto(frische_app + "/sorten/1")
        assert ziel() == ("← Sorten", "/sorten")
        page.goto(frische_app + "/rollen/3")
        assert ziel() == ("← Sorte", "/sorten/1")
        page.goto(frische_app + "/sorten/neu")
        assert ziel() == ("← Sorten", "/sorten")

        # From the stock overview to the list of sorts and on to a sort.
        page.goto(frische_app + "/?location_id=1")
        page.click('a[href="/sorten"]')
        page.wait_for_url("**/sorten")
        assert ziel() == ("← Bestand", "/?location_id=1")  # the filter comes back, too
        page.click('main a[href="/sorten/1"]')
        page.wait_for_url("**/sorten/1")
        assert ziel() == ("← Sorten", "/sorten")
        # Using the link is not "coming from there": the list still leads to the stock.
        zurueck.click()
        page.wait_for_url("**/sorten")
        assert ziel() == ("← Bestand", "/?location_id=1")

        # From the list of rolls, filtered, to a roll: back to that list -
        # also after a button of the roll page has reloaded it.
        page.goto(frische_app + "/rollen?status=packed")
        page.click('main a[href^="/rollen/3"]')
        page.wait_for_url("**/rollen/3**")
        assert ziel() == ("← Rollen", "/rollen?status=packed")  # named like the page it leads to
        with page.expect_navigation():
            page.click('form[action="/rollen/3/auspacken"] button')
        assert ziel() == ("← Rollen", "/rollen?status=packed")  # named like the page it leads to

        # Into a form and out again by saving: the page keeps its way back.
        page.goto(frische_app + "/sorten")
        page.click('main a[href="/sorten/1"]')
        page.wait_for_url("**/sorten/1")
        page.click('main a[href="/sorten/1/bearbeiten"]')
        page.wait_for_url("**/sorten/1/bearbeiten")
        assert ziel() == ("← Testhersteller PLA Basic", "/sorten/1")  # named like the sort
        # the button of the long form is in view, and the bar says what is open (E-263)
        im_bild = """() => { const r = document.querySelector('.speichern-leiste button').getBoundingClientRect();
                             return r.top >= 0 && r.bottom <= window.innerHeight; }"""
        assert page.evaluate(im_bild)
        assert page.locator(".speichern-leiste [role=status]").inner_text() == ""
        page.fill("#name", "PLA Basic neu")
        assert page.locator(".speichern-leiste [role=status]").inner_text() == "Noch nicht gespeichert."
        with page.expect_navigation():
            page.click(".speichern-leiste button")
        assert page.url.endswith("/sorten/1") and "PLA Basic neu" in page.locator("h1").inner_text()
        assert ziel() == ("← Sorten", "/sorten")  # not back into the form
        assert not fehler, fehler
        page.close()


def test_sprunglink_und_markierter_menuepunkt(frische_app, browser):
    """O-71/E-267: the first Tab shows a link that leads past the menu, and
    marking an entry bold does not move the menu."""
    with httpx.Client(base_url=frische_app) as client:
        beispieldaten(client)
        page = browser.new_page()
        page.goto(frische_app + "/rollen")
        sprunglink = page.locator(".sprunglink")
        assert sprunglink.bounding_box()["width"] <= 1  # not in the way while unused
        page.keyboard.press("Tab")
        assert page.evaluate("() => document.activeElement.className") == "sprunglink"
        assert sprunglink.bounding_box()["height"] >= 24 and sprunglink.inner_text() == "Zum Inhalt springen"
        page.keyboard.press("Enter")
        assert page.evaluate("() => document.activeElement.id") == "inhalt"
        # the next Tab is the first control of the content, not the menu again
        page.keyboard.press("Tab")
        assert page.evaluate("() => !!document.activeElement.closest('main')")

        def menue() -> list[float]:
            return page.evaluate(
                "() => Array.from(document.querySelectorAll('header nav a')).map(a => a.getBoundingClientRect().left)"
            )

        marke = "() => { const s = getComputedStyle(document.querySelector('header nav a[aria-current]'));" \
                " return [s.fontWeight, s.textDecorationLine]; }"
        assert page.evaluate(marke) == ["700", "underline"]
        auf_rollen = menue()
        page.goto(frische_app + "/wareneingang")
        assert page.locator("header nav a[aria-current]").inner_text() == "Wareneingang"
        assert menue() == auf_rollen  # every entry stands where it stood
        page.close()


def test_zurueck_nach_einer_seite_ohne_zurueck_link(frische_app, browser):
    """Peter, 2026-12-01: Bestand -> "Rolle erfassen" -> back led to the
    help, because a mark of an earlier back link survived on the stock
    page (which has no back link) and misled the next page."""
    with httpx.Client(base_url=frische_app) as client:
        beispieldaten(client)
        page = browser.new_page()
        zurueck = page.locator(".zurueck-link a")
        page.goto(frische_app + "/hilfe/ueberblick")
        with page.expect_navigation():
            page.evaluate("() => { location.href = '/rollen/neu'; }")  # a real step, with the page before
        zurueck.click()  # back to the help: the mark is set
        page.wait_for_url("**/hilfe/ueberblick")
        page.goto(frische_app + "/?location_id=1")
        page.click('main a[href="/rollen/neu"]')
        page.wait_for_url("**/rollen/neu")
        assert (zurueck.inner_text(), zurueck.get_attribute("href")) == ("← Bestand", "/?location_id=1")
        page.goto(frische_app + "/?location_id=1")
        page.click('main a[href="/sorten/neu"]')
        page.wait_for_url("**/sorten/neu")
        assert zurueck.inner_text() == "← Bestand"
        page.close()


def test_bestand_mindest_und_nachbestellmenge_in_zwei_spalten(frische_app, browser):
    """E-272: two columns, one form - the field of the second cell and the
    button belong to the form of the first one. Numbers right-aligned."""
    with httpx.Client(base_url=frische_app) as client:
        beispieldaten(client)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(frische_app + "/?location_id=1")
        zeile = page.locator("tbody tr").first
        warnung = zeile.locator(".field-warning")
        assert page.evaluate("() => getComputedStyle(document.querySelector('td.zahl')).textAlign") == "right"
        assert page.evaluate("() => getComputedStyle(document.querySelector('input.minimum-stock-input')).textAlign") == "right"
        zeile.locator(".minimum-stock-input").fill("4")
        zeile.locator(".reorder-quantity-input").fill("1")
        assert warnung.is_visible()  # reorder quantity below the minimum
        zeile.locator(".reorder-quantity-input").fill("6")
        assert warnung.is_hidden()
        with page.expect_navigation():
            zeile.locator("button[form]").click()
        zeile = page.locator("tbody tr").first
        assert zeile.locator(".minimum-stock-input").input_value() == "4"
        assert zeile.locator(".reorder-quantity-input").input_value() == "6"
        page.close()


def test_inventur_zaehlt_die_geoeffnete_rolle(frische_app, browser):
    """E-275: while an inventory check runs, opening a roll page counts the
    roll - by the page's script - and "Nicht gefunden" takes it back."""
    with httpx.Client(base_url=frische_app, headers={"origin": frische_app}) as client:
        beispieldaten(client)
        client.post("/inventur/starten", data={"location_id": "1"})
        page = browser.new_page()
        fehler: list[str] = []
        page.on("pageerror", lambda meldung: fehler.append(str(meldung)))
        page.goto(frische_app + "/rollen/3")
        text = page.locator("#inventur-text")
        page.wait_for_function("() => document.getElementById('inventur-text').textContent.includes('gefunden')")
        assert text.inner_text() == "Inventur Werkstatt: Rolle #3 gefunden – 1 von 2."
        assert "1 von 2 gefunden" in client.get("/inventur", headers=HTML).text
        page.click("#inventur-zuruecknehmen")
        page.wait_for_function("() => document.getElementById('inventur-zuruecknehmen').hidden")
        assert text.inner_text() == "Nicht mehr als gefunden gezählt."
        assert "0 von 2 gefunden" in client.get("/inventur", headers=HTML).text
        page.goto(frische_app + "/rollen/4")  # booked in "Keller"
        page.wait_for_function("() => document.getElementById('inventur-text').textContent.includes('Keller')")
        assert "ist in Keller gebucht" in text.inner_text()
        assert not fehler, fehler
        page.close()


def test_inventur_liest_tags_ueber_den_usb_leser(frische_app, browser):
    """E-278: "Tag lesen" on the inventory page counts the roll of each tag
    read - continuously, or one tag per click. The USB helper on the PC is
    played by the test (Playwright answers its local address)."""
    with httpx.Client(base_url=frische_app, headers={"origin": frische_app}) as client:
        beispieldaten(client)  # location 1 (Werkstatt): rolls 2 and 3; roll 4 in "Keller"
        tags = {n: client.post(f"/rollen/{n}/tag-schreiben").json()["tag_id"] for n in (2, 3, 4)}
        client.post("/inventur/starten", data={"location_id": "1"})

        # What the helper hands out, one tag per call; afterwards it waits.
        reihe: list[str] = []
        cors = {"access-control-allow-origin": "*"}

        def helfer(route):
            if route.request.url.endswith("/status"):
                route.fulfill(json={"bereit": True, "leser": "Testleser", "version": "2"}, headers=cors)
            elif reihe:
                naechster = reihe.pop(0)
                route.fulfill(json=naechster if isinstance(naechster, dict) else {"vorhandene_id": naechster}, headers=cors)
            # else: no answer, like a helper waiting for a tag

        page = browser.new_page()
        fehler: list[str] = []
        page.on("pageerror", lambda meldung: fehler.append(str(meldung)))
        page.route("http://127.0.0.1:51823/**", helfer)
        page.goto(frische_app + "/inventur")
        page.wait_for_function("() => !document.getElementById('tag-lesen-knopf').disabled")
        assert page.is_checked("#dauerlesen")  # keep reading is the default

        # Continuous: roll 3 twice (still lying on the reader) and roll 2.
        # ... and a tag another installation wrote (E-279).
        reihe.extend([tags[3], tags[3], tags[2], {"vorhandene_id": "abc", "adresse": "https://anders.example/rollen/9"}])
        page.click("#tag-lesen-knopf")
        page.wait_for_function("() => document.querySelectorAll('#tag-protokoll li').length >= 3")
        assert page.inner_text("#tag-lesen-knopf") == "Lesen beenden"
        assert page.locator("#tag-protokoll li").count() == 3  # roll 3 reported once
        assert "anderen Installation der App beschrieben (https://anders.example)" in page.inner_text("#tag-protokoll li >> nth=0")
        assert page.inner_text("#inventur-zahl") == "2 von 2 gefunden"
        assert page.inner_text("#nicht-gefunden") == "Noch nicht gefunden (0)"
        assert "Alle Rollen, die hier gebucht sind, sind gefunden." in page.inner_text("main")
        page.click("#tag-lesen-knopf")
        assert page.inner_text("#tag-lesen-knopf") == "Tag lesen"
        assert page.inner_text("#tag-hinweis") == "Lesen beendet."

        # One per click, chosen once and kept on this device.
        page.uncheck("#dauerlesen")
        page.reload()
        page.wait_for_function("() => !document.getElementById('tag-lesen-knopf').disabled")
        assert not page.is_checked("#dauerlesen")
        reihe.append(tags[4])  # booked in "Keller": the page shows it below afterwards
        with page.expect_navigation():
            page.click("#tag-lesen-knopf")
        assert page.url.endswith("/inventur#fremd")
        assert "Gefunden, aber anderswo gebucht (1)" in page.inner_text("main")
        assert not fehler, fehler
        page.close()
