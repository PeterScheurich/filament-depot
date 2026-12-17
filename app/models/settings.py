"""Settings for the whole installation, not per device - e.g. which
modules are active (E-36/O-36). Unlike theme/font size/default location
(stored per device in the browser, see app/templates/einstellungen.html),
this applies to everybody who uses this installation.
"""

from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class AppSettings(Base):
    """Exactly one row (id=1) for the whole installation."""

    __tablename__ = "app_settings"

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    # --- Old module switches (before E-214) -----------------------------
    # The five *_aktiv columns below are NOT read any more. Which modules
    # are on is stored in `ModulStatus` and asked via
    # app/core/module_flags.py. The columns stay declared for two reasons:
    # their values are carried over once on an existing installation
    # (schalter_uebernehmen), and existing databases have them as NOT NULL
    # columns - without the declaration, creating this row would fail there.
    nfc_aktiv: Mapped[bool] = mapped_column(default=True)
    etikettendruck_aktiv: Mapped[bool] = mapped_column(default=True)
    # The only module with internet access (SpoolmanDB) - deliberately
    # switchable on its own, not just a module like the others (feedback
    # from Peter, 2026-11-15: some people do not want any external access
    # on principle).
    katalog_aktiv: Mapped[bool] = mapped_column(default=True)
    # Login (E-111): explicit switch instead of automatic. Default off
    # - without login the default user always carries out every action.
    login_aktiv: Mapped[bool] = mapped_column(default=False)
    # QR/tag access without login (E-138): neither allowed on principle
    # nor blocked on principle, the admin decides. Only effective as long
    # as login_aktiv is on.
    qr_tag_ohne_anmeldung: Mapped[bool] = mapped_column(default=False)
    # Mail inbox (O-59/E-36 pattern): default off like login_aktiv -
    # without entered mailbox credentials there is nothing to do here.
    mail_posteingang_aktiv: Mapped[bool] = mapped_column(default=False)


class ModulStatus(Base):
    """Switch of one optional module: one row per module (E-214).

    A table of its own instead of one column per module, so that a new
    module needs no change to the database structure. Read and written
    only through app/core/module_flags.py."""

    __tablename__ = "modul_status"

    key: Mapped[str] = mapped_column(primary_key=True)  # Modul.key
    aktiv: Mapped[bool] = mapped_column()
