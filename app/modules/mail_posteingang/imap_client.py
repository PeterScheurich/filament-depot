"""IMAP fetching for the mail inbox (O-59, part "Posteingang").

Read access only (no writing/deleting in the mailbox, O-59: "das
Postfach braucht nicht einmal Schreibzugriff" [the mailbox does not even
need write access]). Every fetch searches the whole configured period
anew, regardless of read status - duplicates are caught by the existing
detection in the connector (`vorschlaege_speichern`,
`app/modules/konnektoren/basis.py`).
"""

from __future__ import annotations

import email
import imaplib
from datetime import datetime, timedelta, timezone
from email.header import decode_header
from email.utils import parsedate_to_datetime

from app.core.sprache import t
from app.models import Mailbox, MailRegel

# RFC 3501 requires English month abbreviations in the SEARCH date,
# independent of the server/system locale - datetime.strftime("%b") would
# depend on it, hence a fixed list of our own.
_IMAP_MONATE = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


class AbrufFehler(Exception):
    """Connection/login/search on the mailbox failed - the message is
    already meant for the interface."""


def _imap_datum(zeitpunkt: datetime) -> str:
    return f"{zeitpunkt.day:02d}-{_IMAP_MONATE[zeitpunkt.month - 1]}-{zeitpunkt.year}"


def _header_dekodieren(wert: str | None) -> str:
    """Subject/sender can be RFC 2047 encoded (e.g. "=?UTF-8?..."), turned
    back into readable text once, centrally, here."""
    if not wert:
        return ""
    teile = decode_header(wert)
    ergebnis = []
    for text, kodierung in teile:
        if isinstance(text, bytes):
            ergebnis.append(text.decode(kodierung or "utf-8", errors="replace"))
        else:
            ergebnis.append(text)
    return "".join(ergebnis)


def _datum_dekodieren(wert: str | None) -> datetime | None:
    """Mail date for the review (Peter, 2026-11-27: "fehlt mir auf jeden
    Fall" [I definitely miss it]) - naive (no time zone) in UTC, matching
    the other timestamps of the app. If the header is missing or cannot
    be read, rather None than a guessed date."""
    if not wert:
        return None
    try:
        zeitpunkt = parsedate_to_datetime(wert)
    except (TypeError, ValueError):
        return None
    if zeitpunkt.tzinfo is not None:
        zeitpunkt = zeitpunkt.astimezone(timezone.utc).replace(tzinfo=None)
    return zeitpunkt


def text_teil(rohdaten: bytes) -> str:
    """Only for the rule criterion "Text enthält" (text contains) - raw
    content, not yet cleared of HTML tags, is enough for a simple
    substring search, a similar approach to `_html_teil` in the Bambu
    connector, but here plain text takes precedence instead of HTML being
    required."""
    nachricht = email.message_from_bytes(rohdaten)
    html_fallback = None
    for teil in nachricht.walk():
        inhaltstyp = teil.get_content_type()
        if inhaltstyp not in ("text/plain", "text/html"):
            continue
        payload = teil.get_payload(decode=True)
        if payload is None:
            continue
        text = payload.decode(teil.get_content_charset() or "utf-8", errors="replace")
        if inhaltstyp == "text/plain":
            return text
        html_fallback = html_fallback or text
    return html_fallback or ""


def _enthaelt_alle_woerter(gesucht: str, text: str) -> bool:
    """Several words, order does not matter, each must occur - same
    pattern as the catalogue color/label filter (E-172), not an exact
    string. Peter, 2026-11-27: an order number in the middle of the
    subject ("Ihre Bestellung EN799910621415043072 wurde bestätigt") would
    otherwise never trigger a plain substring search."""
    woerter = gesucht.lower().split()
    text_klein = text.lower()
    return all(wort in text_klein for wort in woerter)


def regel_passt(regel: MailRegel, absender: str, betreff: str, text: str) -> bool:
    """All filled-in criteria must match (AND, Peter 2026-11-27) - an
    empty criterion does not restrict."""
    if regel.absender_enthaelt and not _enthaelt_alle_woerter(regel.absender_enthaelt, absender):
        return False
    if regel.betreff_enthaelt and not _enthaelt_alle_woerter(regel.betreff_enthaelt, betreff):
        return False
    if regel.text_enthaelt and not _enthaelt_alle_woerter(regel.text_enthaelt, text):
        return False
    return True


def _verbinden_und_anmelden(
    host: str, port: int, benutzername: str, kennwort: str, ordner: str
) -> imaplib.IMAP4_SSL:
    """Connect, sign in, choose folder - shared core of `mails_abrufen`
    and `verbindung_testen` (E-188, Peter 2026-11-27: connection test
    before creating), so both use the same error handling. The calling
    function closes the connection again."""
    try:
        verbindung = imaplib.IMAP4_SSL(host, port)
    except OSError as fehler:
        raise AbrufFehler(t("modul.mail_posteingang.fehler.verbindung", host=host, fehler=fehler)) from fehler
    try:
        verbindung.login(benutzername, kennwort)
    except imaplib.IMAP4.error as fehler:
        verbindung.logout()
        raise AbrufFehler(t("modul.mail_posteingang.fehler.anmeldung", fehler=fehler)) from fehler
    status, _ = verbindung.select(f'"{ordner}"', readonly=True)
    if status != "OK":
        verbindung.logout()
        raise AbrufFehler(t("modul.mail_posteingang.fehler.ordner", ordner=ordner))
    return verbindung


def verbindung_testen(host: str, port: int, benutzername: str, kennwort: str, ordner: str) -> None:
    """Only connect/sign in/choose folder, without searching - for the
    connection test button before creating/saving a mailbox. Raises
    `AbrufFehler` with a readable message, returns nothing otherwise."""
    verbindung = _verbinden_und_anmelden(host, port, benutzername, kennwort, ordner)
    try:
        verbindung.logout()
    except OSError:
        pass


def mails_abrufen(postfach: Mailbox, zeitraum_tage: int) -> list[tuple[str, str, datetime | None, bytes]]:
    """Connects, searches folder and period and returns for each match
    (sender, subject, date, raw bytes of the whole mail) - not yet
    filtered by rules, the caller does that. The period comes as a
    parameter, not from the mailbox itself - it belongs to the rule
    (E-191, Peter 2026-11-27), two rules on the same mailbox can have
    different time windows."""
    seit = datetime.utcnow() - timedelta(days=zeitraum_tage)
    verbindung = _verbinden_und_anmelden(
        postfach.imap_host, postfach.imap_port, postfach.benutzername,
        postfach.kennwort, postfach.ordner,
    )
    try:
        status, daten = verbindung.search(None, "SINCE", _imap_datum(seit))
        if status != "OK":
            raise AbrufFehler(t("modul.mail_posteingang.fehler.suche"))
        treffer = []
        for mail_id in daten[0].split():
            status, msg_daten = verbindung.fetch(mail_id, "(RFC822)")
            if status != "OK" or not msg_daten or msg_daten[0] is None:
                continue
            rohdaten = msg_daten[0][1]
            nachricht = email.message_from_bytes(rohdaten)
            absender = _header_dekodieren(nachricht.get("From"))
            betreff = _header_dekodieren(nachricht.get("Subject"))
            datum = _datum_dekodieren(nachricht.get("Date"))
            treffer.append((absender, betreff, datum, rohdaten))
        return treffer
    finally:
        try:
            verbindung.logout()
        except OSError:
            pass
