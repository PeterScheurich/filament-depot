"""Building blocks of the surface are defined in one place (layout round,
part C): their colours are variables, one set per theme. A theme that
lacks a variable would silently fall back to the colours of another one.
"""
from __future__ import annotations

import re
from pathlib import Path

STIL = (Path(__file__).resolve().parent.parent / "app" / "static" / "style.css").read_text(encoding="utf-8")
# Not colours: the same in every theme.
OHNE_FARBE = {"--content-max-width", "--target-size", "--schrift-titel", "--schrift-abschnitt",
              "--schrift-text", "--schrift-neben"}


def _variablen(block: str) -> set[str]:
    return set(re.findall(r"(--[a-z-]+)\s*:", block)) - OHNE_FARBE


def _block(anfang: str) -> str:
    """The declarations of the first rule that starts with `anfang`."""
    start = STIL.index(anfang)
    return STIL[STIL.index("{", start) + 1 : STIL.index("}", start)]


def test_jedes_schema_legt_dieselben_farben_fest():
    hell = _variablen(_block(":root {"))
    dunkel_system = STIL[STIL.index("@media (prefers-color-scheme: dark)") :]
    assert _variablen(_block('html[data-theme="hell"]')) == hell
    assert _variablen(_block('html[data-theme="dunkel"]')) == hell
    assert _variablen(_block('html[data-theme="hell-kontrast"]')) == hell
    assert _variablen(_block('html[data-theme="dunkel-kontrast"]')) == hell
    assert _variablen(dunkel_system[dunkel_system.index(":root {") : dunkel_system.index("}")]) == hell
    assert {"--button-bg", "--button-bg-hover", "--button-border", "--field-border"} <= hell


def test_farbe_schrift_und_gewicht_stehen_nur_in_den_variablen():
    """Layout round, part E: a scheme changes the look by its variables
    alone. Outside the blocks that define them, no rule may carry a colour,
    a font or a weight of its own - it would stay the same in every scheme.
    What is fixed on purpose (QR box, environment marker) is a `--fest-`
    variable, and no scheme sets one."""
    ohne_kommentare = re.sub(r"/\*.*?\*/", "", STIL, flags=re.S)
    definitionen = r'(:root|html\[data-theme="[a-z-]+"\])\s*\{[^{}]*\}'
    assert re.findall(definitionen, ohne_kommentare)  # guards the search itself
    regeln = re.sub(definitionen, "", ohne_kommentare)
    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(", regeln)
    assert set(re.findall(r"font-weight:\s*([^;]+);", regeln)) == {f"var(--gewicht-{g})" for g in ("normal", "betont", "fett")}
    assert set(re.findall(r"font-family:\s*([^;]+);", regeln)) == {"var(--schriftart)", "var(--schriftart-fest)", "inherit"}
    for anfang in ('html[data-theme="hell"]', 'html[data-theme="dunkel"]',
                   'html[data-theme="hell-kontrast"]', 'html[data-theme="dunkel-kontrast"]'):
        assert "--fest-" not in _block(anfang)
    assert "--fest-" not in _variablen(_block(":root {"))


def test_knopf_hat_flaeche_und_rahmen_aus_den_variablen():
    """E-254: a button is tinted and has a border of its own - a field has
    neither; and no rule gives a button a fixed colour instead."""
    knopf = _block(".button,\nbutton {")
    assert "background: var(--button-bg);" in knopf and "border: 1px solid var(--button-border);" in knopf
    # E-259: locked is recognizable by its form (dashed, no face) and
    # stays readable - no half opacity any more.
    gesperrt = _block("button:disabled,")
    assert "background: transparent;" in gesperrt and "border: 1px dashed var(--field-border);" in gesperrt
    assert "color: var(--text-secondary);" in gesperrt and "opacity: 1;" in gesperrt
    feld = _block(':where(input:not([type="checkbox"], ')
    assert "background: transparent;" in feld and "var(--field-border)" in feld


def test_feld_aussehen_haengt_nicht_am_behaelter():
    """E-276: border, face and padding of a field belong to the field, not
    to the form or row around it - otherwise a field moved into another
    container falls back to the browser's look (grey, wide)."""
    regeln = re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", STIL, flags=re.S))
    for auswahl, inhalt in regeln:
        auswahl = " ".join(auswahl.split())
        # a container class followed by a field: ".form input", ".filter-bar select" ...
        if re.search(r"\.[\w-]+\s+(input|select|textarea)\b", auswahl) and ":disabled" not in auswahl:
            for eigenschaft in ("background:", "border:", "padding:", "border-radius:"):
                assert eigenschaft not in inhalt, f"{auswahl} sets {eigenschaft} of a field"


def test_jedes_feld_hat_den_rahmen_der_felder():
    """E-255: the border of a field has a colour of its own (3:1 against
    the page). No rule may draw a field with the lighter colour of lines
    and cards again."""
    regeln = re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", STIL, flags=re.S))
    mit_feldrahmen = 0
    for auswahl, inhalt in regeln:
        ist_feld = re.search(r"(^|[\s,>])(input|select|textarea)\b|-suche\b", auswahl)
        if ist_feld and "border" in inhalt and "var(--border-strong)" in inhalt:
            raise AssertionError(f"field drawn with the colour of lines: {' '.join(auswahl.split())}")
        mit_feldrahmen += "var(--field-border)" in inhalt
    assert mit_feldrahmen == 6  # guards the search itself (E-276: one rule for all fields)


def test_knoepfe_und_felder_sind_ueberall_mindestens_44_px_hoch():
    """E-256: one rule for all, on a PC as on a phone - not a class on
    single elements. The size is one variable."""
    assert "--target-size: 44px;" in _block(":root {")
    knopf = _block(".button,\nbutton {")
    assert "min-height: var(--target-size);" in knopf and "min-width: var(--target-size);" in knopf
    feld = _block(':where(input:not([type="checkbox"])')
    assert "min-height: var(--target-size);" in feld and "box-sizing: border-box;" in feld
    kaestchen = _block(":where(label:has(> input:is(")
    assert "min-height: var(--target-size);" in kaestchen
    # the size stands in one place only - nowhere a fixed 44 px next to it
    assert re.sub(r"/\*.*?\*/", "", STIL, flags=re.S).count("44px") == 1


def test_die_klasse_fuer_44_px_steht_nur_noch_an_anderem():
    """Buttons and fields are 44 px by themselves; `ziel-44` is left for
    what is neither: a link that stands alone, a label around a check box."""
    vorlagen = Path(__file__).resolve().parent.parent / "app" / "templates"
    for vorlage in sorted(vorlagen.glob("*.html")):
        text = vorlage.read_text(encoding="utf-8")
        for marke in re.findall(r"<(?:button|input|select|textarea)\b[^>]*>", text, re.S):
            assert "ziel-44" not in marke, (vorlage.name, marke[:80])


def test_symbole_sind_gezeichnet_und_nicht_aus_der_schrift_des_geraets(neue_installation):
    """E-257: a symbol is a drawing in the colour of the text - the same on
    every device. No template may carry one of the old characters, and the
    help shows the drawing where its text writes the character."""
    from seiten import HTML, beispieldaten

    from app.core.symbole import SYMBOLE, ZEICHEN, symbol, symbole_einsetzen

    vorlagen = Path(__file__).resolve().parent.parent / "app" / "templates"
    for vorlage in sorted(vorlagen.glob("*.html")):
        text = vorlage.read_text(encoding="utf-8")
        for zeichen in list(ZEICHEN) + ["✖", "★"]:
            assert zeichen not in text, (vorlage.name, zeichen)
        for name in re.findall(r'symbol\("([^"]*)"', text):
            assert name in SYMBOLE, (vorlage.name, name)

    bild = str(symbol("loeschen"))
    assert bild.startswith('<svg class="symbol" viewBox="0 0 24 24" aria-hidden="true"') and "currentColor" not in bild
    assert "stroke: currentColor;" in _block(".symbol {")  # the colour comes from the text around it
    assert symbole_einsetzen("<p>mit <strong>💾</strong> oder ✏️</p>").count("<svg") == 2

    client = neue_installation()
    beispieldaten(client)
    hilfe = client.get("/hilfe/einstellungen", headers=HTML).text
    assert 'class="symbol symbol-im-text"' in hilfe and not any(zeichen in hilfe for zeichen in ZEICHEN)
    standorte = client.get("/standorte", headers=HTML).text
    # pencil and bin per row, the sign of the app (E-261) and two in the menu
    assert standorte.count('<svg class="symbol"') == 2 * 2 + 3



def test_ein_symbol_steht_nur_in_zeilen_und_im_menue(neue_installation):
    """E-258: a symbol button only where there is no room for a word - in
    the row of a list or table, in the row of the roll with its status,
    next to the heading of the thing it acts on, and in the menu. Every
    form ends with a word. Checked on every page as it is delivered."""
    from html.parser import HTMLParser

    from seiten import HTML, alle_seiten, anmeldung_einrichten, beispieldaten

    OHNE_ENDE = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr",
                 "path", "circle"}
    ZEILE = {"material-row", "roll-row", "page-actions"}

    class Sucher(HTMLParser):
        def __init__(self):
            super().__init__()
            self.offen: list[tuple[str, set[str]]] = []
            self.funde: list[str] = []
            self.symbolknoepfe = 0

        def handle_starttag(self, tag, attrs):
            klassen = set((dict(attrs).get("class") or "").split())
            if "icon-button" in klassen:
                self.symbolknoepfe += 1
                in_zeile = any(t in ("li", "tr") or k & ZEILE for t, k in self.offen)
                if not in_zeile:
                    self.funde.append(dict(attrs).get("aria-label") or str(attrs))
            if "icon-nav-link" in klassen:
                assert any(t == "nav" for t, _ in self.offen), attrs
            if tag not in OHNE_ENDE:
                self.offen.append((tag, klassen))

        def handle_endtag(self, tag):
            if tag in OHNE_ENDE:  # "<path/>" reports an end as well
                return
            while self.offen and self.offen.pop()[0] != tag:
                pass

    client = neue_installation()
    beispieldaten(client)
    gesamt = 0

    def pruefen(phase: str) -> None:
        nonlocal gesamt
        for seite in (s for s in alle_seiten(["einstellungen"]) if s.phase == phase and not s.route.startswith("(")):
            sucher = Sucher()
            sucher.feed(client.get(seite.url, headers=HTML).text)
            assert not sucher.funde, f"{seite.name}: symbol button outside a row: {sucher.funde}"
            gesamt += sucher.symbolknoepfe

    pruefen("offen")
    anmeldung_einrichten(client)
    pruefen("admin")
    assert gesamt >= 25  # guards the search itself: it must find the buttons



def test_menue_markiert_den_bereich_und_der_sprunglink_steht_vorn(neue_installation):
    """E-267: the menu marks the entry of the area one is in - named for
    screen readers, bold and underlined for the eye. O-71: the first stop
    of the keyboard is a link past the menu to the content."""
    from seiten import HTML, beispieldaten

    from app.core.web import menue_bereich

    menue = ["/", "/rollen", "/wareneingang", "/hilfe", "/einstellungen", "/etiketten"]
    erwartet = {
        "/": "/", "/sorten": "/", "/sorten/1/bearbeiten": "/", "/bestand-zusammenfassung": "/",
        "/rollen": "/rollen", "/rollen/3": "/rollen",
        "/rollen/neu": "/wareneingang", "/rollen/erfasst": "/wareneingang", "/katalog": "/wareneingang",
        "/wareneingang/positionen": "/wareneingang",
        "/etiketten": "/etiketten",
        "/standorte": "/einstellungen", "/lager/1/bearbeiten": "/einstellungen", "/materialien": "/einstellungen",
        "/spulentypen": "/einstellungen", "/hersteller": "/einstellungen", "/einstellungen/module": "/einstellungen",
        "/hilfe/module": "/hilfe",
        "/anmelden": None, "/rollenspiel": None,  # only whole parts of an address count
    }
    for pfad, bereich in erwartet.items():
        assert menue_bereich(pfad, menue) == bereich, pfad

    client = neue_installation()
    beispieldaten(client)

    def kopf(adresse: str) -> str:
        return client.get(adresse, headers=HTML).text.split("</header>")[0]

    # the page of the entry itself is "page", a page below it "true" - and only one entry is marked
    assert '<a href="/rollen" data-text="Rollen" aria-current="page">Rollen</a>' in kopf("/rollen")
    rolle = kopf("/rollen/3")
    assert '<a href="/rollen" data-text="Rollen" aria-current="true">Rollen</a>' in rolle and rolle.count("aria-current") == 1
    assert '<a href="/" data-text="Bestand" aria-current="true">Bestand</a>' in kopf("/sorten/1")
    assert '<a href="/einstellungen" aria-current="true" class="icon-nav-link"' in kopf("/standorte")
    assert '<a href="/hilfe" aria-current="page" class="icon-nav-link"' in kopf("/hilfe")
    markiert = _block(".app-header nav a[aria-current] {")
    assert "font-weight: var(--gewicht-fett);" in markiert and "text-decoration: underline;" in markiert  # form, not colour

    seite = client.get("/rollen/3", headers=HTML).text
    assert re.search(r'<body>\s*<a class="sprunglink" href="#inhalt">Zum Inhalt springen</a>', seite)
    assert '<main id="inhalt" tabindex="-1"' in seite



def test_schrift_hat_vier_stufen_und_keine_weitere_groesse():
    """E-273: four steps of type and no size of its own anywhere - before,
    the stylesheet had ten different sizes, many for one place only."""
    regeln = re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", STIL, flags=re.S))
    stufen = set()
    for auswahl, inhalt in regeln:
        for wert in re.findall(r"font-size:\s*([^;]+);", inhalt):
            if "data-schriftgroesse" in auswahl:
                continue  # the setting itself
            assert wert.startswith("var(--schrift-"), (" ".join(auswahl.split()), wert)
            stufen.add(wert)
    assert stufen == {f"var(--schrift-{s})" for s in ("titel", "abschnitt", "text", "neben")}
    kopf = _block(".stock-table th {")
    assert "color: var(--text-primary);" in kopf and "font-weight: var(--gewicht-betont);" in kopf
    assert ":is(h1, h2, h3, .page-actions) + p.hint," in STIL  # explanations below a heading are text


def test_schriftgroesse_wirkt_ueberall():
    """E-50: the font size setting has four steps and acts on everything -
    so every step of type is relative to it (rem), none fixed in px."""
    for stufe, wert in (("klein", "87.5%"), ("normal", "100%"), ("gross", "112.5%"), ("sehr-gross", "125%")):
        assert f'html[data-schriftgroesse="{stufe}"] {{ font-size: {wert}; }}' in STIL, stufe
    stufen = dict(re.findall(r"--schrift-(\w+):\s*([^;]+);", STIL))
    assert set(stufen) == {"titel", "abschnitt", "text", "neben"}
    assert all(wert.endswith("rem") for wert in stufen.values()), stufen


def test_verborgen_bleibt_verborgen():
    """O-92: one rule keeps everything with the hidden attribute hidden,
    whatever "display" an element sets itself - instead of one rule per
    element, each found only after it once went wrong."""
    regeln = re.findall(r"([^{}]*\[hidden\][^{}]*)\{([^}]*)\}", STIL)
    assert [(auswahl.strip().splitlines()[-1], inhalt.strip()) for auswahl, inhalt in regeln] == [
        ("[hidden]", "display: none !important;")
    ]


def test_listenknoepfe_kommen_aus_den_bausteinen():
    """O-92: the edit and delete buttons of list rows and the note why a
    bin is locked stand once in _macros.html; a list uses the building
    blocks instead of its own copy."""
    vorlagen = Path(__file__).resolve().parent.parent / "app" / "templates"
    for vorlage in sorted(vorlagen.glob("*.html")):
        if vorlage.name == "_macros.html":
            continue
        text = vorlage.read_text(encoding="utf-8")
        assert '{{ symbol("bearbeiten") }}' not in text, vorlage.name
        assert 'id="sperr-grund-verwendet"' not in text, vorlage.name
        # The roll page has the one bin that is no list button: it has
        # reasons of its own (used up, not packed, no login; E-266).
        if vorlage.name != "rolle.html":
            assert '{{ symbol("loeschen") }}' not in text, vorlage.name
