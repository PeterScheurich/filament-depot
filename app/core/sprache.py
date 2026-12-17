"""Languages of the user interface (E-52, E-221).

Every text a user reads comes from a text file per language, addressed by a
key - no text is written into templates or code:

    app/sprachen/<language>.toml                 texts of the basic product
    app/modules/<module>/sprachen/<language>.toml   texts a module brings along

A key is the path through the file, with dots: the entry `auspacken` in the
section `[rolle]` is `rolle.auspacken`. Texts of a module get the prefix
`modul.<module>.` automatically, so a module cannot collide with the core.

German is the reference: it must contain every key. A text missing in
another language is shown in German (tests/test_sprache.py lists what is
missing; the list may only shrink).

Which language a request gets (sprache_ermitteln): the one chosen on the
page "Darstellung & Vorbelegung" (stored per browser, in a cookie, because
the server has to deliver the page in the right language already), else the
language of the browser, else German.

Templates get `t` handed in (vorlagen_kontext). Python code that puts a
text together - an error message, the answer to a script - imports `t`
from here: SpracheMiddleware notes the language of the request being
answered, so `t("fehler.name_leer")` needs no request handed through.
"""

from __future__ import annotations

import tomllib
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path

from markupsafe import Markup, escape
from starlette.requests import Request

APP = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Sprache:
    code: str  # name of the text file, value of the cookie
    name: str  # as shown in the selection, in the language itself
    html: str  # value of <html lang="...">, read by screen readers
    # Language codes of a browser (Accept-Language) that select it without
    # an own choice. Empty: only by own choice.
    browser: tuple[str, ...] = ()
    # Every sentence on a line of its own, as Leichte Sprache wants it
    # (E-306): in its help chapters a line break in the file is one on
    # the page (app/core/hilfe.py).
    zeile_fuer_zeile: bool = False


SPRACHEN: dict[str, Sprache] = {
    sprache.code: sprache
    for sprache in (
        Sprache("de", "Deutsch", "de", ("de",)),
        Sprache("en", "English", "en", ("en",)),
        # German in Leichte Sprache (E-52, E-306): rule-based easy-to-read
        # German. Still German for a screen reader.
        Sprache("de-leicht", "Leichte Sprache", "de", zeile_fuer_zeile=True),
    )
}
STANDARD = "de"
COOKIE = "sprache"

# While pages still contain fixed German text (the list in
# tests/noch_feste_texte.json is not empty), no language but German is
# complete - the selection says so. True since the list is empty (E-245);
# a test keeps the two in step.
UMSTELLUNG_ABGESCHLOSSEN = True


def _flach(tabelle: dict, vorsilbe: str = "") -> dict[str, str]:
    """{"rolle": {"auspacken": "..."}} -> {"rolle.auspacken": "..."}"""
    ergebnis: dict[str, str] = {}
    for name, wert in tabelle.items():
        if isinstance(wert, dict):
            ergebnis.update(_flach(wert, f"{vorsilbe}{name}."))
        else:
            ergebnis[f"{vorsilbe}{name}"] = str(wert)
    return ergebnis


def _datei_lesen(pfad: Path, vorsilbe: str = "") -> dict[str, str]:
    if not pfad.is_file():
        return {}
    with pfad.open("rb") as datei:
        return _flach(tomllib.load(datei), vorsilbe)


def kataloge_laden() -> dict[str, dict[str, str]]:
    """All texts of all languages: {language: {key: text}}."""
    kataloge: dict[str, dict[str, str]] = {}
    for code in SPRACHEN:
        texte = _datei_lesen(APP / "sprachen" / f"{code}.toml")
        for modul_ordner in sorted((APP / "modules").iterdir()):
            texte.update(
                _datei_lesen(modul_ordner / "sprachen" / f"{code}.toml", f"modul.{modul_ordner.name}.")
            )
        kataloge[code] = texte
    return kataloge


KATALOGE = kataloge_laden()


def uebersetze(sprache: str, schluessel: str, **werte: object) -> str:
    """The text for a key in a language. `werte` fill placeholders like
    {name}. Missing in that language: the German text. Missing in German
    too (a mistake, caught by the tests): the key itself in brackets, so it
    is visible on the page instead of breaking it."""
    text = KATALOGE.get(sprache, {}).get(schluessel)
    if text is None:
        text = KATALOGE[STANDARD].get(schluessel)
    if text is None:
        return f"⟦{schluessel}⟧"
    return text.format(**werte) if werte else text


def uebersetze_anzahl(sprache: str, schluessel: str, anzahl: int, **werte: object) -> str:
    """A text whose wording depends on a number: "1 Rolle" / "3 Rollen".
    The text files have two entries below the key for it, `eins` and
    `viele`; both may use {anzahl}. (German and English only know these two
    forms; a language with more would need more entries here.)"""
    form = "eins" if anzahl == 1 else "viele"
    return uebersetze(sprache, f"{schluessel}.{form}", anzahl=anzahl, **werte)


def sprache_ermitteln(request: Request) -> str:
    gewaehlt = request.cookies.get(COOKIE)
    if gewaehlt in SPRACHEN:
        return gewaehlt
    # "de-DE,de;q=0.9,en;q=0.8": browsers list the preferred language first.
    for eintrag in request.headers.get("accept-language", "").split(","):
        kuerzel = eintrag.split(";")[0].strip().lower()
        for sprache in SPRACHEN.values():
            if any(kuerzel == b or kuerzel.startswith(b + "-") for b in sprache.browser):
                return sprache.code
    return STANDARD


def uebersetzer(request: Request) -> Callable[..., str]:
    """The function t(key, **values) for the language of this request,
    as templates get it."""
    sprache = sprache_ermitteln(request)

    def text(schluessel: str, **werte: object) -> str:
        return uebersetze(sprache, schluessel, **werte)

    return text


# --- texts in Python code -------------------------------------------------------
#
# The language of the request that is being answered right now. Every
# request is answered in a task of its own and has its own copy of this
# value; page functions that FastAPI runs in a worker thread see it too.
# Outside of a request (start-up, a function called by a test) it is German.
_sprache_der_anfrage: ContextVar[str] = ContextVar("sprache_der_anfrage", default=STANDARD)


class SpracheMiddleware:
    """Notes the language of every request before anything else answers
    it. A plain ASGI middleware on purpose: it runs in the task of the
    request, so the value is also there for the error pages."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http":
            _sprache_der_anfrage.set(sprache_ermitteln(Request(scope)))
        await self.app(scope, receive, send)


def aktuelle_sprache() -> str:
    """The language of the request being answered (see SpracheMiddleware)."""
    return _sprache_der_anfrage.get()


def unvollstaendig(code: str) -> bool:
    """Whether the selection marks a language as not complete yet: while
    pages still contain fixed German text, or while its own text file
    lacks entries - Simplified German, until it is written (E-221)."""
    if code == STANDARD:
        return False
    return not UMSTELLUNG_ABGESCHLOSSEN or bool(set(KATALOGE[STANDARD]) - set(KATALOGE.get(code, {})))


def t(schluessel: str, **werte: object) -> str:
    """The text for a key in the language of the current request."""
    return uebersetze(_sprache_der_anfrage.get(), schluessel, **werte)


def tn(schluessel: str, anzahl: int, **werte: object) -> str:
    """Like t, for a text whose wording depends on a number."""
    return uebersetze_anzahl(_sprache_der_anfrage.get(), schluessel, anzahl, **werte)


def tk(schluessel: str) -> str:
    """Marks a key that is kept in a list and translated later with
    t(...): returns it unchanged. The check for unused and unknown texts
    (tests/test_sprache.py) finds keys by t("..."), tn("...") and tk("...")."""
    return schluessel


def vorlagen_kontext(request: Request) -> dict:
    """What every template gets: `t` and the facts about the language."""
    sprache = sprache_ermitteln(request)
    eigene_wahl = request.cookies.get(COOKIE)

    def tn(schluessel: str, anzahl: int, **werte: object) -> str:
        return uebersetze_anzahl(sprache, schluessel, anzahl, **werte)

    def th(schluessel: str, **werte: object) -> Markup:
        """A sentence with markup inside, usually a link: the text has a
        placeholder ({link}) and gets the finished markup as a value, e.g.
        from the macro `verweis`. Every other value - a name from the
        catalog or from a mail - is escaped here, so such a sentence can
        never carry foreign markup into the page."""
        text = KATALOGE.get(sprache, {}).get(schluessel) or KATALOGE[STANDARD].get(schluessel)
        if text is None:
            return escape(f"⟦{schluessel}⟧")
        return escape(text).format(**werte)  # Markup.format escapes the values

    return {
        "t": uebersetzer(request),
        "tn": tn,  # texts with a number: tn("allgemein.rollen", 3)
        "th": th,  # sentences with a link inside, see the macro `verweis`
        "sprache": sprache,
        "html_lang": SPRACHEN[sprache].html,
        "sprachen": list(SPRACHEN.values()),
        # "" = no own choice, the browser's language decides
        "sprache_gewaehlt": eigene_wahl if eigene_wahl in SPRACHEN else "",
        "sprache_cookie_name": COOKIE,
        "sprache_unvollstaendig": unvollstaendig,
    }
