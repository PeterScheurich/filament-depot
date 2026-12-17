"""Mail inbox module (O-59, part "Posteingang"): search mailboxes via
IMAP for order mails and assign them to a connector by rule.

A mailbox can have several rules; each rule checks a mail against its
own criteria (combined with AND, Peter 2026-11-27: rather several clear
rules than nested logic). The rule itself is a pure filter, without any
relation to a connector (E-198, Peter 2026-11-27: "structure"
consideration) - which connector(s) a found mail goes to is only chosen
at "Regel ausführen" (run rule), and one rule can also feed several
target connectors. If a mail matches several rules, all of them run
(see app/modules/mail_posteingang/, no "first rule only" switch - safe
thanks to the duplicate detection in the connector itself).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, ForeignKey, Integer, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Mailbox(Base):
    """A mailbox readable via IMAP. Credentials deliberately in plain text
    (O-59, Peter 2026-11-25: "without much fuss, but point it out
    explicitly when entering") - the warning is in the form, not here."""

    __tablename__ = "mailbox"

    id: Mapped[int] = mapped_column(primary_key=True)
    bezeichnung: Mapped[str] = mapped_column(String(100))
    imap_host: Mapped[str] = mapped_column(String(200))
    imap_port: Mapped[int] = mapped_column(Integer, default=993)
    benutzername: Mapped[str] = mapped_column(String(200))
    kennwort: Mapped[str] = mapped_column(String(200))
    # Default "INBOX" (pattern similar to E-187: selectable per mailbox
    # instead of fixed, Peter 2026-11-27: "always better optional than
    # strict").
    ordner: Mapped[str] = mapped_column(String(100), default="INBOX")
    # Old column, no longer used: the period moved to the rule (E-191). In
    # a database created before that it is NOT NULL without a default, so
    # it stays declared with a harmless value - otherwise creating a
    # mailbox fails there (found on 2026-11-29, E-245). The same reason as
    # for `MailRegel.connector` below: there is no DROP COLUMN in
    # app/core/migrationen.py.
    zeitraum_tage: Mapped[int] = mapped_column(Integer, default=7)
    aktiv: Mapped[bool] = mapped_column(default=True)

    regeln: Mapped[list["MailRegel"]] = relationship(
        back_populates="mailbox", order_by="MailRegel.id"
    )


class MailRegel(Base):
    """A search rule within a mailbox. All filled-in criteria must match
    (AND, Peter 2026-11-27) - empty fields do not restrict."""

    __tablename__ = "mail_regel"

    id: Mapped[int] = mapped_column(primary_key=True)
    mailbox_id: Mapped[int] = mapped_column(ForeignKey("mailbox.id"))
    bezeichnung: Mapped[str] = mapped_column(String(100))
    absender_enthaelt: Mapped[str | None] = mapped_column(String(200), nullable=True)
    betreff_enthaelt: Mapped[str | None] = mapped_column(String(200), nullable=True)
    text_enthaelt: Mapped[str | None] = mapped_column(String(200), nullable=True)
    # Old single-field column, no longer used (E-198: the connector choice
    # moves from the rule definition to "Regel ausführen" (run rule), see
    # `connectors` below - Peter, 2026-11-27: a filter rule could have
    # several target connectors in future, e.g. a separate accessories
    # module next to the filament import). In the existing database this
    # column is NOT NULL without a server default - so it stays declared
    # with a harmless empty-string default (no DROP COLUMN in this
    # mechanism, see app/core/migrationen.py), otherwise every new rule
    # would fail on it.
    connector: Mapped[str] = mapped_column(String(50), default="")
    aktiv: Mapped[bool] = mapped_column(default=True)
    # How many days back a fetch searches. Stored per rule, so two rules
    # of the same mailbox can look back differently far; set in the form
    # of the rule (E-244, before that on the page that ran the rules).
    zeitraum_tage: Mapped[int] = mapped_column(Integer, default=7)
    # Target connector(s) (E-198): a list, because one rule may feed
    # several connectors. Set in the form of the rule (E-244).
    connectors: Mapped[list[str]] = mapped_column(JSON, default=list)

    mailbox: Mapped[Mailbox] = relationship(back_populates="regeln")


class MailFund(Base):
    """A mail found during a fetch and not yet processed (O-63) -
    intermediate step before the connector: first look at it here and
    deselect, only then `Konnektor.verarbeiten()` runs. Short-lived, no
    history: emptied again at the next fetch of the same rule or after
    accepting on the finds page (app/main.py)."""

    __tablename__ = "mail_fund"

    id: Mapped[int] = mapped_column(primary_key=True)
    regel_id: Mapped[int] = mapped_column(ForeignKey("mail_regel.id"))
    absender: Mapped[str] = mapped_column(String(300))
    betreff: Mapped[str] = mapped_column(String(300))
    # From the Date header of the mail, not when it was found (Peter,
    # 2026-11-27: "definitely missing for me" in the overview). If the
    # header is missing or cannot be read, it stays NULL instead of a
    # guessed value.
    datum: Mapped[datetime | None] = mapped_column(nullable=True)
    rohdaten: Mapped[bytes] = mapped_column(LargeBinary)
    # Recorded on the find itself (E-198), not only looked up via the
    # rule - so that on accepting, what was actually selected at fetch
    # time is preserved, even if the rule was configured differently in
    # the meantime.
    connectors: Mapped[list[str]] = mapped_column(JSON, default=list)

    regel: Mapped[MailRegel] = relationship()
