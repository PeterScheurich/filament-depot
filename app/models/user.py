"""Users, sessions and API tokens for the login module (Anmeldung)
(E-111 to E-117, E-137 to E-140).

Always exists in the database (creating a table does no harm), but only
takes effect while the module Anmeldung is switched on - see
app/modules/anmeldung/. Without login the default user always carries
out every action (E-116), entirely without these tables.
"""

from __future__ import annotations

import enum
from datetime import datetime, timedelta

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Rolle(str, enum.Enum):
    """Three levels (E-117), no more: admin additionally manages
    users/sessions, standard and "nur lesen" (read only) differ only in
    writing (both may read tags/QR codes, only admin and standard may
    write)."""

    ADMIN = "admin"
    STANDARD = "standard"
    NUR_LESEN = "nur_lesen"


class User(Base):
    """A user account. Only relevant while the user management is active
    (E-111) - deliberately kept simple (E-139)."""

    __tablename__ = "user"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    rolle: Mapped[Rolle] = mapped_column(default=Rolle.STANDARD)
    # Forces the entry of a new, self-chosen password at the next login -
    # both at the very first login of a newly created account and after
    # an admin reset (E-137), entirely without a mail function.
    muss_passwort_aendern: Mapped[bool] = mapped_column(Boolean, default=True)
    aktiv: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)


# A session that has not been used for this many days ends by itself
# (E-235). A device in regular use stays signed in; a forgotten or lost
# one loses its access without anybody having to think of it.
SITZUNG_TAGE_OHNE_NUTZUNG = 90


class UserSession(Base):
    """A login on a device (E-116: stays until signed out or revoked -
    or, E-235, not used for 90 days). An admin sees all sessions with
    all details stored here (E-140, deliberately no short version)."""

    __tablename__ = "user_session"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"))
    token: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    last_used_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    user_agent: Mapped[str | None] = mapped_column(String(300), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(nullable=True)

    user: Mapped[User] = relationship()

    @property
    def ist_abgelaufen(self) -> bool:
        """Not used for too long (E-235). Nothing is written for this:
        the state follows from "last used" whenever it is asked for."""
        return datetime.utcnow() - self.last_used_at > timedelta(days=SITZUNG_TAGE_OHNE_NUTZUNG)


class ApiToken(Base):
    """Access for external integrations (e.g. Home Assistant),
    independent of the user management (E-115) - also works in simple
    operation without login."""

    __tablename__ = "api_token"

    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column(String(100))
    token_hash: Mapped[str] = mapped_column(String(200))
    schreibend: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    last_used_at: Mapped[datetime | None] = mapped_column(nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(nullable=True)
