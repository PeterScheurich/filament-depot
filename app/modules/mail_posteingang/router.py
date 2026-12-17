"""Pages of the mail inbox module (O-59, E-188 ff.).

Two places (E-242, E-244):
- daily work under "Wareneingang": one page with one button that fetches
  the order mails, and below it the mails found, to choose from;
- setting up under the settings: mailboxes and rules. Period and target
  of a rule are part of the rule.

Moved here from app/main.py with E-215. Whether the module is switched on
is NOT checked in these functions: the core blocks every address of a
module that is off before a page is reached (app/main.py, _modul_sperre,
from the patterns in modul.py). So every address defined here must match
those patterns - tests/test_module.py checks that.
"""

from __future__ import annotations

from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.sprache import t, tn
from app.core.templates import templates
from app.core.web import hole_oder_404, redirect_with_error, zurueck_ziel
from app.models import MailFund, MailRegel, Mailbox
from app.modules.anmeldung.auth import admin_erforderlich
from app.modules.konnektoren.basis import vorschlaege_speichern
from app.modules.konnektoren.verzeichnis import (
    KONNEKTOR_HINWEISE,
    KONNEKTOR_LABELS,
    KONNEKTOREN_FUER_POSTEINGANG,
    POSITIONEN_SEITE,
)
from app.modules.mail_posteingang.imap_client import (
    AbrufFehler,
    mails_abrufen,
    regel_passt,
    text_teil,
    verbindung_testen,
)

router = APIRouter()

# Mailboxes hold the one password the app stores readable (O-74 point 4):
# with login on, only an admin sets them up - like modules, API access and
# accounts. Fetching mails and the rules stay open to every account that
# may write.
NUR_ADMIN = [Depends(admin_erforderlich)]

# The page of daily work, and the list of rules under the settings.
ABRUF_SEITE = "/wareneingang/postfach"
REGELN_SEITE = "/einstellungen/posteingang/regeln"


def _mit_meldung(seite: str, erfolg: str = "", fehler: str = "") -> RedirectResponse:
    """Back to a page with what happened - both kinds at once are possible
    (one rule found something, another could not reach its mailbox)."""
    meldungen = {name: text for name, text in (("erfolg", erfolg), ("fehler", fehler)) if text}
    anhang = f"?{urlencode(meldungen)}" if meldungen else ""
    return RedirectResponse(f"{seite}{anhang}", status_code=303)


def _ziele(gewaehlt: list[str]) -> list[str]:
    """The chosen targets of a rule, reduced to connectors that exist."""
    return [name for name in KONNEKTOREN_FUER_POSTEINGANG if name in gewaehlt]


def _zeitraum(tage: int) -> int:
    return max(1, min(999, tage))


def _regel_suchen(session: Session, regel: MailRegel) -> tuple[int, int]:
    """Search the mailbox of one rule within the period of the rule
    (E-191). What matches is only stored as `MailFund` - no connector is
    called yet, the mails found are looked at and chosen first (O-63).
    Every find keeps the targets the rule had at that moment. Finds of the
    same rule that were not taken over yet are discarded before, otherwise
    fetching twice would list every mail twice. Returns (mails checked,
    mails matching); an `AbrufFehler` is passed on to the caller."""
    connectors = list(regel.connectors)
    mails = mails_abrufen(regel.mailbox, regel.zeitraum_tage)
    session.execute(delete(MailFund).where(MailFund.regel_id == regel.id))
    anzahl_treffer = 0
    for absender, betreff, datum, rohdaten in mails:
        text = text_teil(rohdaten) if regel.text_enthaelt else ""
        if not regel_passt(regel, absender, betreff, text):
            continue
        session.add(
            MailFund(
                regel_id=regel.id, absender=absender, betreff=betreff, datum=datum,
                rohdaten=rohdaten, connectors=connectors,
            )
        )
        anzahl_treffer += 1
    session.commit()
    return len(mails), anzahl_treffer


def _ergebnis(regel: MailRegel, geprueft: int, passend: int) -> str:
    return t("modul.mail_posteingang.meldung.ergebnis", regel=regel.bezeichnung, geprueft=geprueft, passend=passend)


@router.get("/einstellungen/posteingang", response_class=HTMLResponse, dependencies=NUR_ADMIN)
def einstellungen_posteingang(
    request: Request, fehler: str = "", erfolg: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    """Overview of the mailboxes (O-59). The module is switched on and off
    like all others on the module page (E-214)."""
    postfaecher = session.execute(
        select(Mailbox).order_by(func.lower(Mailbox.bezeichnung))
    ).scalars().all()
    return templates.TemplateResponse(
        request,
        "einstellungen_posteingang.html",
        {"postfaecher": postfaecher, "fehler": fehler or None, "erfolg": erfolg or None},
    )


@router.post("/einstellungen/posteingang/verbindungstest", dependencies=NUR_ADMIN)
def posteingang_verbindungstest(
    imap_host: str = Form(...),
    imap_port: int = Form(993),
    benutzername: str = Form(...),
    kennwort: str = Form(""),
    ordner: str = Form("INBOX"),
    postfach_id: int | None = Form(None),
    session: Session = Depends(get_session),
) -> dict:
    """Check connection/login before a mailbox is created/changed (Peter,
    2026-11-27) - a route of its own instead of a side effect on creating,
    so a wrong password is not noticed only after saving and the entered
    values are not lost (JSON instead of a redirect, the form stays
    unchanged). On the edit page the password field stays empty (the
    stored one is never sent to the browser, O-74): then the test uses
    the stored password of that mailbox."""
    if not kennwort and postfach_id is not None:
        postfach = session.get(Mailbox, postfach_id)
        kennwort = postfach.kennwort if postfach is not None else ""
    try:
        verbindung_testen(imap_host.strip(), imap_port, benutzername.strip(), kennwort, ordner.strip() or "INBOX")
    except AbrufFehler as fehler:
        return {"ok": False, "fehler": str(fehler)}
    return {"ok": True}


@router.post("/einstellungen/posteingang/postfaecher", dependencies=NUR_ADMIN)
def postfach_anlegen(
    bezeichnung: str = Form(...),
    imap_host: str = Form(...),
    imap_port: int = Form(993),
    benutzername: str = Form(...),
    kennwort: str = Form(...),
    ordner: str = Form("INBOX"),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    session.add(
        Mailbox(
            bezeichnung=bezeichnung.strip(),
            imap_host=imap_host.strip(),
            imap_port=imap_port,
            benutzername=benutzername.strip(),
            kennwort=kennwort,
            ordner=ordner.strip() or "INBOX",
        )
    )
    session.commit()
    return RedirectResponse("/einstellungen/posteingang", status_code=303)


@router.get("/einstellungen/posteingang/postfaecher/{postfach_id}", response_class=HTMLResponse, dependencies=NUR_ADMIN)
def postfach_bearbeiten_formular(
    postfach_id: int,
    request: Request,
    fehler: str = "",
    erfolg: str = "",
    session: Session = Depends(get_session),
) -> HTMLResponse:
    postfach = hole_oder_404(session, Mailbox, postfach_id, t("modul.mail_posteingang.fehler.postfach_nicht_gefunden"))
    return templates.TemplateResponse(
        request,
        "postfach_form.html",
        {
            "postfach": postfach,
            "fehler": fehler or None,
            "erfolg": erfolg or None,
        },
    )


@router.post("/einstellungen/posteingang/postfaecher/{postfach_id}", dependencies=NUR_ADMIN)
def postfach_bearbeiten(
    postfach_id: int,
    bezeichnung: str = Form(...),
    imap_host: str = Form(...),
    imap_port: int = Form(993),
    benutzername: str = Form(...),
    kennwort: str = Form(""),
    ordner: str = Form("INBOX"),
    aktiv: bool = Form(default=False),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    postfach = hole_oder_404(session, Mailbox, postfach_id, t("modul.mail_posteingang.fehler.postfach_nicht_gefunden"))
    # An empty field keeps the stored password: the page never shows it
    # (O-74). Only a mailbox without any password needs one now.
    if not kennwort and not postfach.kennwort:
        return redirect_with_error(
            f"/einstellungen/posteingang/postfaecher/{postfach_id}",
            t("modul.mail_posteingang.fehler.kennwort_fehlt"),
        )
    postfach.bezeichnung = bezeichnung.strip()
    postfach.imap_host = imap_host.strip()
    postfach.imap_port = imap_port
    postfach.benutzername = benutzername.strip()
    if kennwort:
        postfach.kennwort = kennwort
    postfach.ordner = ordner.strip() or "INBOX"
    postfach.aktiv = aktiv
    session.commit()
    return RedirectResponse(
        f"/einstellungen/posteingang/postfaecher/{postfach_id}", status_code=303
    )


@router.post("/einstellungen/posteingang/postfaecher/{postfach_id}/loeschen", dependencies=NUR_ADMIN)
def postfach_loeschen(
    postfach_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    postfach = session.get(Mailbox, postfach_id)
    if postfach is not None:
        regel_ids = session.execute(
            select(MailRegel.id).where(MailRegel.mailbox_id == postfach_id)
        ).scalars().all()
        if regel_ids:
            session.execute(delete(MailFund).where(MailFund.regel_id.in_(regel_ids)))
        session.execute(delete(MailRegel).where(MailRegel.mailbox_id == postfach_id))
        session.delete(postfach)
        session.commit()
    return RedirectResponse("/einstellungen/posteingang", status_code=303)


@router.get(ABRUF_SEITE, response_class=HTMLResponse)
def mail_abrufen_seite(
    request: Request, fehler: str = "", erfolg: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    """The one page of daily work (E-244): a button that fetches, and
    below it the mails found, to choose from before they are handed to
    their connector (O-63). No table of rules here - which mailboxes are
    searched for what is set up once, under the settings."""
    regeln = session.execute(
        select(MailRegel).join(Mailbox).order_by(func.lower(Mailbox.bezeichnung), MailRegel.id)
    ).scalars().all()
    aktive = [regel for regel in regeln if regel.aktiv and regel.mailbox.aktiv]
    funde = session.execute(
        select(MailFund).join(MailRegel).order_by(MailRegel.bezeichnung, MailFund.id)
    ).scalars().all()
    return templates.TemplateResponse(
        request,
        "mail_abrufen.html",
        {
            "eingerichtet": bool(regeln),
            "aktive_regeln": aktive,
            "anzahl_postfaecher": len({regel.mailbox_id for regel in aktive}),
            # An active rule without a target finds nothing - said on the
            # page before the button is pressed, not only afterwards.
            "ohne_ziel": [regel for regel in aktive if not _ziele(regel.connectors)],
            "funde": funde,
            "fehler": fehler or None,
            "erfolg": erfolg or None,
        },
    )


@router.post(f"{ABRUF_SEITE}/abrufen")
def mail_abrufen(session: Session = Depends(get_session)) -> RedirectResponse:
    """Run every active rule of every active mailbox. What one rule finds
    or fails at does not stop the others."""
    regeln = session.execute(
        select(MailRegel).join(Mailbox)
        .where(MailRegel.aktiv.is_(True), Mailbox.aktiv.is_(True))
        .order_by(func.lower(Mailbox.bezeichnung), MailRegel.id)
    ).scalars().all()
    if not regeln:
        return redirect_with_error(ABRUF_SEITE, t("modul.mail_posteingang.meldung.keine_aktive_regel"))
    erfolge = []
    fehler = []
    for regel in regeln:
        if not _ziele(regel.connectors):
            fehler.append(t("modul.mail_posteingang.abrufen.ohne_ziel", regel=regel.bezeichnung))
            continue
        try:
            erfolge.append(_ergebnis(regel, *_regel_suchen(session, regel)))
        except AbrufFehler as abruf_fehler:
            fehler.append(t("modul.mail_posteingang.meldung.fehler", regel=regel.bezeichnung, fehler=str(abruf_fehler)))
    return _mit_meldung(ABRUF_SEITE, erfolg=" / ".join(erfolge), fehler=" / ".join(fehler))


@router.post(f"{ABRUF_SEITE}/uebernehmen")
def mail_funde_uebernehmen(
    ausgewaehlt: list[int] = Form(default=[]),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    alle_funde = session.execute(select(MailFund)).scalars().all()
    ausgewaehlte_ids = set(ausgewaehlt)
    anzahl_verarbeitet = 0
    anzahl_neu = 0
    for fund in alle_funde:
        if fund.id in ausgewaehlte_ids:
            # Several target connectors possible (E-198) - e.g. in future
            # a filament and an accessories import from the same mail.
            for connector_name in fund.connectors:
                konnektor = KONNEKTOREN_FUER_POSTEINGANG.get(connector_name)
                if konnektor is None:
                    continue
                vorschlaege = konnektor.verarbeiten(fund.rohdaten)
                anzahl_neu += vorschlaege_speichern(session, konnektor.name, vorschlaege)
            anzahl_verarbeitet += 1
        # After the decision the whole pile is cleared, the deselected ones
        # too - nothing stays "open" beyond this pass.
        session.delete(fund)
    session.commit()
    meldung = t(
        "modul.mail_posteingang.meldung.eingelesen",
        mails=tn("modul.mail_posteingang.meldung.mails_eingelesen", anzahl_verarbeitet),
        positionen=tn("modul.mail_posteingang.meldung.neue_positionen", anzahl_neu),
    )
    # New positions: straight on to where they are worked through - one page
    # for every connector (E-240). Nothing new: stay on this page.
    return _mit_meldung(POSITIONEN_SEITE if anzahl_neu else ABRUF_SEITE, erfolg=meldung)


def _konnektor_labels() -> dict[str, str]:
    """The name of every connector in the language of the request."""
    return {name: t(schluessel) for name, schluessel in KONNEKTOR_LABELS.items()}


def _konnektoren_fuer_formular() -> list[dict]:
    labels = _konnektor_labels()
    return [
        {
            "name": n,
            "label": labels.get(n, n),
            "hinweis": t(KONNEKTOR_HINWEISE[n]) if n in KONNEKTOR_HINWEISE else None,
        }
        for n in KONNEKTOREN_FUER_POSTEINGANG
    ]


@router.get(REGELN_SEITE, response_class=HTMLResponse)
def mail_regeln_liste(
    request: Request, fehler: str = "", erfolg: str = "", session: Session = Depends(get_session)
) -> HTMLResponse:
    """A page of its own for rules, independent of the single mailbox
    (Peter, 2026-11-27: "sehr sperrig gelöst" [solved very clumsily] if
    one always has to go through the mailbox credentials for it) - a rule
    mostly stays unchanged when moving to another mail address, only the
    mailbox changes."""
    postfaecher = session.execute(
        select(Mailbox).order_by(func.lower(Mailbox.bezeichnung))
    ).scalars().all()
    regeln = session.execute(
        select(MailRegel).join(Mailbox).order_by(func.lower(Mailbox.bezeichnung), MailRegel.id)
    ).scalars().all()
    return templates.TemplateResponse(
        request,
        "mail_regeln.html",
        {
            "regeln": regeln,
            "postfaecher": postfaecher,
            "konnektoren": _konnektoren_fuer_formular(),
            "konnektor_labels": _konnektor_labels(),
            # A new rule starts with the only target there is; with several
            # connectors the choice is left to the user.
            "ziele_neu": list(KONNEKTOREN_FUER_POSTEINGANG) if len(KONNEKTOREN_FUER_POSTEINGANG) == 1 else [],
            "fehler": fehler or None,
            "erfolg": erfolg or None,
        },
    )


@router.post(REGELN_SEITE)
def mail_regel_anlegen(
    mailbox_id: int = Form(...),
    bezeichnung: str = Form(...),
    absender_enthaelt: str = Form(""),
    betreff_enthaelt: str = Form(""),
    text_enthaelt: str = Form(""),
    zeitraum_tage: int = Form(7),
    connectors: list[str] = Form(default=[]),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    ziel = REGELN_SEITE
    postfach = session.get(Mailbox, mailbox_id)
    if postfach is None:
        return redirect_with_error(ziel, t("modul.mail_posteingang.regel.postfach_fehlt"))
    if not (absender_enthaelt.strip() or betreff_enthaelt.strip() or text_enthaelt.strip()):
        return redirect_with_error(ziel, t("modul.mail_posteingang.regel.kriterium_fehlt"))
    if not _ziele(connectors):
        return redirect_with_error(ziel, t("modul.mail_posteingang.regel.ziel_fehlt"))
    session.add(
        MailRegel(
            mailbox_id=mailbox_id,
            bezeichnung=bezeichnung.strip(),
            absender_enthaelt=absender_enthaelt.strip() or None,
            betreff_enthaelt=betreff_enthaelt.strip() or None,
            text_enthaelt=text_enthaelt.strip() or None,
            zeitraum_tage=_zeitraum(zeitraum_tage),
            connectors=_ziele(connectors),
        )
    )
    session.commit()
    return RedirectResponse(ziel, status_code=303)


@router.post(REGELN_SEITE + "/{regel_id}/abrufen")
def mail_regel_abrufen(regel_id: int, session: Session = Depends(get_session)) -> RedirectResponse:
    """Fetch for one rule only - for trying a rule out while setting it up
    (E-244). Also works for a rule that is switched off. What it finds
    waits on the page of daily work like every other find."""
    regel = hole_oder_404(session, MailRegel, regel_id, t("modul.mail_posteingang.fehler.regel_nicht_gefunden"))
    if not _ziele(regel.connectors):
        return redirect_with_error(REGELN_SEITE, t("modul.mail_posteingang.abrufen.ohne_ziel", regel=regel.bezeichnung))
    try:
        geprueft, passend = _regel_suchen(session, regel)
    except AbrufFehler as abruf_fehler:
        return redirect_with_error(
            REGELN_SEITE, t("modul.mail_posteingang.meldung.fehler", regel=regel.bezeichnung, fehler=str(abruf_fehler))
        )
    return _mit_meldung(ABRUF_SEITE if passend else REGELN_SEITE, erfolg=_ergebnis(regel, geprueft, passend))


@router.get("/einstellungen/posteingang/regeln/{regel_id}/bearbeiten", response_class=HTMLResponse)
def mail_regel_bearbeiten_formular(
    regel_id: int,
    request: Request,
    fehler: str = "",
    zurueck: str | None = None,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    regel = hole_oder_404(session, MailRegel, regel_id, t("modul.mail_posteingang.fehler.regel_nicht_gefunden"))
    postfaecher = session.execute(
        select(Mailbox).order_by(func.lower(Mailbox.bezeichnung))
    ).scalars().all()
    return templates.TemplateResponse(
        request,
        "mail_regel_form.html",
        {
            "regel": regel,
            "postfaecher": postfaecher,
            "konnektoren": _konnektoren_fuer_formular(),
            "fehler": fehler or None,
            "zurueck_ziel": zurueck_ziel(zurueck),
        },
    )


@router.post("/einstellungen/posteingang/regeln/{regel_id}/bearbeiten")
def mail_regel_bearbeiten(
    regel_id: int,
    mailbox_id: int = Form(...),
    bezeichnung: str = Form(...),
    absender_enthaelt: str = Form(""),
    betreff_enthaelt: str = Form(""),
    text_enthaelt: str = Form(""),
    zeitraum_tage: int = Form(7),
    connectors: list[str] = Form(default=[]),
    aktiv: bool = Form(default=False),
    zurueck: str | None = Form(default=None),
    session: Session = Depends(get_session),
) -> RedirectResponse:
    regel = hole_oder_404(session, MailRegel, regel_id, t("modul.mail_posteingang.fehler.regel_nicht_gefunden"))
    from urllib.parse import quote
    anhang = f"&zurueck={quote(zurueck)}" if zurueck else ""
    ziel = f"/einstellungen/posteingang/regeln/{regel_id}/bearbeiten"

    def mit_fehler(nachricht: str) -> RedirectResponse:
        return RedirectResponse(f"{ziel}?fehler={quote(nachricht)}{anhang}", status_code=303)

    if session.get(Mailbox, mailbox_id) is None:
        return mit_fehler(t("modul.mail_posteingang.regel.postfach_fehlt"))
    if not (absender_enthaelt.strip() or betreff_enthaelt.strip() or text_enthaelt.strip()):
        return mit_fehler(t("modul.mail_posteingang.regel.kriterium_fehlt"))
    if not _ziele(connectors):
        return mit_fehler(t("modul.mail_posteingang.regel.ziel_fehlt"))
    regel.mailbox_id = mailbox_id
    regel.bezeichnung = bezeichnung.strip()
    regel.absender_enthaelt = absender_enthaelt.strip() or None
    regel.betreff_enthaelt = betreff_enthaelt.strip() or None
    regel.text_enthaelt = text_enthaelt.strip() or None
    regel.zeitraum_tage = _zeitraum(zeitraum_tage)
    regel.connectors = _ziele(connectors)
    regel.aktiv = aktiv
    session.commit()
    # Back to where editing was started from (Peter, 2026-11-27: do not
    # make navigation more complicated than necessary), otherwise to the
    # rule overview as the usual case so far.
    return RedirectResponse(zurueck_ziel(zurueck) or REGELN_SEITE, status_code=303)


@router.post("/einstellungen/posteingang/regeln/{regel_id}/loeschen")
def mail_regel_loeschen(
    regel_id: int, session: Session = Depends(get_session)
) -> RedirectResponse:
    regel = session.get(MailRegel, regel_id)
    if regel is not None:
        session.execute(delete(MailFund).where(MailFund.regel_id == regel_id))
        session.delete(regel)
        session.commit()
    return RedirectResponse(REGELN_SEITE, status_code=303)
