"""The symbols of buttons, drawn for this app (E-257).

Before, a symbol was a character from the font of the device (an emoji):
its colour, shape and size were up to the device, and several were hardly
visible on the face of a button. Now every symbol is a small drawing in
the colour of the text around it - the same on every device, with the
contrast of the text, in both themes.

One place for all of them:
- templates write {{ symbol("loeschen") }} inside a button or link that
  carries its name as title and aria-label (the drawing itself is hidden
  from screen readers);
- texts of the help may keep writing the character (💾, ✏️ ...): when a
  help page is shown, `symbole_einsetzen` replaces it by the drawing.
"""

from __future__ import annotations

from markupsafe import Markup

# name -> the lines of the drawing, on a field of 24 x 24
SYMBOLE: dict[str, str] = {
    "bearbeiten": '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13 7l4 4"/>',
    "speichern": '<path d="M5 4h11l3 3v13H5z"/><path d="M8 4v5h7V4"/><path d="M8 20v-6h8v6"/>',
    "loeschen": (
        '<path d="M4 7h16"/><path d="M9 7V4h6v3"/><path d="M6 7l1 13h10l1-13"/><path d="M10 11v6M14 11v6"/>'
    ),
    "abbrechen": '<path d="M6 6l12 12M18 6L6 18"/>',
    "standard": '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1.1 5.9-5.3-2.9-5.3 2.9 1.1-5.9-4.3-4.1 5.9-.8z"/>',
    "abmelden": '<path d="M10 4H5v16h5"/><path d="M14 8l4 4-4 4"/><path d="M18 12H9"/>',
    "einstellungen": (
        '<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="7"/>'
        '<path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.2 2.2M16.9 16.9l2.2 2.2M4.9 19.1l2.2-2.2M16.9 7.1l2.2-2.2"/>'
    ),
    # The sign of the app in the head of every page (E-261): the spool
    # with the arrow and the strand of the app icon, as lines.
    "app": (
        '<circle cx="13" cy="7.5" r="5"/><circle cx="13" cy="7.5" r="1.4"/>'
        '<path d="M13 12.5v5.5"/><path d="M10 15.5l3 3 3-3"/><path d="M3.5 19.5c2.5 2 6 2.2 8.5.8"/>'
    ),
    # States in tables (E-260): there / done, and missing / still open.
    "haken": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "offen": '<circle cx="12" cy="12" r="7.5"/>',
    "warnung": '<path d="M12 4L21.5 20h-19z"/><path d="M12 10v4.5"/><path d="M12 17.3v.1"/>',
    "hilfe": (
        '<circle cx="12" cy="12" r="9"/><path d="M9.6 9.4a2.5 2.5 0 1 1 3.7 2.2c-.9.5-1.3 1.1-1.3 2.1"/>'
        '<path d="M12 17.2v.1"/>'
    ),
}

# The characters the help texts use for a symbol. The pencil comes with
# and without the invisible sign that asks for the coloured form.
ZEICHEN: dict[str, str] = {
    "✏️": "bearbeiten",
    "✏": "bearbeiten",
    "💾": "speichern",
    "🗑️": "loeschen",
    "🗑": "loeschen",
    "⎋": "abmelden",
    "⚙️": "einstellungen",
    "⚙": "einstellungen",
    "⚠️": "warnung",
    "⚠": "warnung",
    "✓": "haken",
    "○": "offen",
}


def symbol(name: str, im_text: bool = False) -> Markup:
    """The drawing for `name`. An unknown name is an error of the template
    and must not pass silently as an empty button."""
    klasse = "symbol symbol-im-text" if im_text else "symbol"
    return Markup(
        f'<svg class="{klasse}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{SYMBOLE[name]}</svg>'
    )


def zustand(name: str, text: str) -> Markup:
    """A yes/no state in the row of a table as a symbol (E-260): the tick
    for "there / done", the empty circle for "missing / still open".
    Unlike the symbol of a button it stands alone, so it carries its name
    itself - as tooltip and for screen readers. `text` is escaped."""
    return Markup('<span class="zustand" role="img" aria-label="{0}" title="{0}">{1}</span>').format(
        text, symbol(name)
    )


def symbole_einsetzen(html: str) -> str:
    """Replace the characters of symbols in a finished help page by the
    drawings, so the help shows what the buttons show."""
    for zeichen, name in ZEICHEN.items():
        if zeichen in html:
            html = html.replace(zeichen, str(symbol(name, im_text=True)))
    return html
