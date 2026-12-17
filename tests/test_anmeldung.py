"""Login module: accounts, sessions and the rules that protect them
(E-111 to E-117, E-137 to E-140). Test accounts only exist in the throwaway
installation of each test.
"""

from __future__ import annotations

import re

from fastapi.testclient import TestClient

from seiten import ADMIN, HTML, NEUES_KONTO, anmelden, anmeldung_einrichten

NEUES_KENNWORT = "selbst-gewaehlt-1"
ABGELEHNT = 401  # login refused: the form is shown again, with a message


def zweiter_browser(client) -> TestClient:
    """Another client for the same installation, with its own cookies."""
    return TestClient(client.app, follow_redirects=False)


def muss_sich_anmelden(antwort) -> bool:
    return antwort.status_code == 303 and antwort.headers["location"].startswith("/anmelden")


def test_neues_konto_muss_zuerst_ein_eigenes_kennwort_setzen(neue_installation):
    admin = neue_installation()
    anmeldung_einrichten(admin)  # admin plus account "neu" with a provisional password
    neu = zweiter_browser(admin)

    # Wrong password: stays on the login page with a message, no session.
    antwort = neu.post("/anmelden", data={"username": NEUES_KONTO[0], "password": "falsch"})
    assert antwort.status_code == ABGELEHNT and "<form" in antwort.text and not neu.cookies
    assert muss_sich_anmelden(neu.get("/", headers=HTML))

    anmelden(neu, NEUES_KONTO)
    # Whatever is opened leads to "set your own password" first.
    assert neu.get("/", headers=HTML).headers["location"] == "/passwort-setzen"
    assert neu.get("/passwort-setzen", headers=HTML).status_code == 200
    antwort = neu.post("/passwort-setzen", data={"neues_passwort": NEUES_KENNWORT, "passwort_wiederholen": "anders"})
    assert antwort.status_code == 400 and "<form" in antwort.text  # form again, with a message
    assert neu.get("/sorten", headers=HTML).headers["location"] == "/passwort-setzen"
    antwort = neu.post("/passwort-setzen", data={"neues_passwort": NEUES_KENNWORT, "passwort_wiederholen": NEUES_KENNWORT})
    assert antwort.status_code == 303
    assert neu.get("/", headers=HTML).status_code == 200

    # The provisional password is no longer valid, the own one is.
    dritter = zweiter_browser(admin)
    assert dritter.post("/anmelden", data={"username": NEUES_KONTO[0], "password": NEUES_KONTO[1]}).status_code == ABGELEHNT
    anmelden(dritter, (NEUES_KONTO[0], NEUES_KENNWORT))


def test_nur_admins_verwalten_konten_module_und_anmeldung(neue_installation):
    admin = neue_installation()
    anmeldung_einrichten(admin)
    neu = zweiter_browser(admin)
    anmelden(neu, NEUES_KONTO)
    neu.post("/passwort-setzen", data={"neues_passwort": NEUES_KENNWORT, "passwort_wiederholen": NEUES_KENNWORT})

    for adresse in ["/einstellungen/benutzer", "/einstellungen/sitzungen", "/einstellungen/benutzer/1/bearbeiten"]:
        assert neu.get(adresse, headers=HTML).status_code == 403, adresse
    assert neu.post("/einstellungen/module", data={}, headers=HTML).status_code == 403
    assert neu.post("/einstellungen/benutzer/1/loeschen", headers=HTML).status_code == 403
    assert neu.post("/einstellungen/anmeldung/deaktivieren", data={"password": NEUES_KENNWORT}, headers=HTML).status_code == 403
    # Nothing of that happened.
    assert admin.get("/einstellungen/benutzer", headers=HTML).status_code == 200
    assert admin.get("/etiketten", headers=HTML).status_code == 200  # modules still on (the catalog starts off, E-270)


def test_letztes_admin_konto_ist_geschuetzt(neue_installation):
    admin = neue_installation()
    anmeldung_einrichten(admin)
    # The only admin can neither demote, deactivate nor delete itself.
    for daten in ({"rolle": "standard", "aktiv": "on"}, {"rolle": "admin"}):
        antwort = admin.post("/einstellungen/benutzer/1/bearbeiten", data=daten)
        assert "fehler=" in antwort.headers["location"], daten
    assert "fehler=" in admin.post("/einstellungen/benutzer/1/loeschen").headers["location"]
    assert admin.get("/einstellungen/benutzer", headers=HTML).status_code == 200

    # With a second admin it works.
    admin.post("/einstellungen/benutzer/2/bearbeiten", data={"rolle": "admin", "aktiv": "on"})
    antwort = admin.post("/einstellungen/benutzer/1/bearbeiten", data={"rolle": "standard", "aktiv": "on"})
    assert "fehler=" not in antwort.headers["location"]
    assert admin.get("/einstellungen/benutzer", headers=HTML).status_code == 403  # no longer an admin


def test_deaktivieren_zuruecksetzen_widerrufen_loeschen(neue_installation):
    admin = neue_installation()
    anmeldung_einrichten(admin)
    neu = zweiter_browser(admin)
    anmelden(neu, NEUES_KONTO)
    neu.post("/passwort-setzen", data={"neues_passwort": NEUES_KENNWORT, "passwort_wiederholen": NEUES_KENNWORT})
    assert neu.get("/", headers=HTML).status_code == 200

    # Deactivated: the running session ends at once, logging in is refused.
    admin.post("/einstellungen/benutzer/2/bearbeiten", data={"rolle": "standard"})
    assert muss_sich_anmelden(neu.get("/", headers=HTML))
    assert neu.post("/anmelden", data={"username": NEUES_KONTO[0], "password": NEUES_KENNWORT}).status_code == ABGELEHNT
    admin.post("/einstellungen/benutzer/2/bearbeiten", data={"rolle": "standard", "aktiv": "on"})

    # Password reset by the admin: the account has to choose its own again.
    admin.post("/einstellungen/benutzer/2/passwort-zuruecksetzen", data={"neues_passwort": "vom-admin-1"})
    neu = zweiter_browser(admin)
    anmelden(neu, (NEUES_KONTO[0], "vom-admin-1"))
    assert neu.get("/", headers=HTML).headers["location"] == "/passwort-setzen"
    neu.post("/passwort-setzen", data={"neues_passwort": NEUES_KENNWORT, "passwort_wiederholen": NEUES_KENNWORT})
    assert neu.get("/", headers=HTML).status_code == 200

    # Revoking a session logs that browser out; the admin's own stays.
    sitzungen = admin.get("/einstellungen/sitzungen", headers=HTML).text
    zeilen = re.findall(r"<tr>.*?</tr>", sitzungen, flags=re.S)
    offene_von_neu = [
        int(re.search(r"/einstellungen/sitzungen/(\d+)/widerrufen", zeile).group(1))
        for zeile in zeilen
        if f'<td data-label="Benutzer">{NEUES_KONTO[0]}</td>' in zeile and "/widerrufen" in zeile
    ]
    assert offene_von_neu, "keine offene Sitzung des Kontos in der Liste"
    for nummer in offene_von_neu:
        assert admin.post(f"/einstellungen/sitzungen/{nummer}/widerrufen").status_code == 303
    assert muss_sich_anmelden(neu.get("/", headers=HTML))
    assert admin.get("/", headers=HTML).status_code == 200

    # Deleted account: gone from the list, cannot log in.
    admin.post("/einstellungen/benutzer/2/loeschen")
    assert NEUES_KONTO[0] not in re.findall(r"<strong>([^<]+)</strong>", admin.get("/einstellungen/benutzer", headers=HTML).text)
    assert neu.post("/anmelden", data={"username": NEUES_KONTO[0], "password": NEUES_KENNWORT}).status_code == ABGELEHNT


def test_abschalten_nur_mit_kennwort_konten_bleiben(neue_installation):
    admin = neue_installation()
    anmeldung_einrichten(admin)
    antwort = admin.post("/einstellungen/anmeldung/deaktivieren", data={"password": "falsch"})
    assert "fehler=" in antwort.headers["location"]
    fremd = zweiter_browser(admin)
    assert muss_sich_anmelden(fremd.get("/", headers=HTML))  # still on

    antwort = admin.post("/einstellungen/anmeldung/deaktivieren", data={"password": ADMIN[1]})
    assert "fehler=" not in antwort.headers["location"]
    assert fremd.get("/", headers=HTML).status_code == 200  # everybody has access again
    assert fremd.get("/anmelden", headers=HTML).status_code == 403  # the module's own pages are off

    # Switching on again needs no new account: the old ones are still there.
    assert fremd.post("/einstellungen/anmeldung/aktivieren").status_code == 303
    assert muss_sich_anmelden(fremd.get("/", headers=HTML))
    anmelden(fremd, ADMIN)
    assert fremd.get("/einstellungen/benutzer", headers=HTML).status_code == 200


def test_anmeldung_auf_englisch(neue_installation):
    """Step 3 of the languages (E-221): the pages of the module."""
    admin = neue_installation()

    def seite(client, adresse: str, sprache: str = "en") -> str:
        # the language goes into the cookies of the browser, next to the
        # cookie of the session - a cookie header of its own would replace it
        client.cookies.set("sprache", sprache)
        text = client.get(adresse, headers=HTML).text
        assert "⟦" not in text, adresse
        return text

    aus = seite(admin, "/einstellungen/anmeldung")
    for text in ["<h1>Login</h1>", "← Settings", "Basic state: exactly one access for everyone", "Switch login on",
                 "First account: admin", "The account you create here is the admin account.", ">User name<", ">Repeat password<"]:
        assert text in aus, text

    anmeldung_einrichten(admin)
    an = seite(admin, "/einstellungen/anmeldung")
    for text in ["Login is on.", "<strong>Manage users</strong>", "<strong>Sessions</strong>", "QR/tag access without signing in",
                 "Switch login off", 'aria-label="Save QR/tag access"']:
        assert text in an, text

    benutzer = seite(admin, "/einstellungen/benutzer")
    for text in ["<h1>Users</h1>", "← Login", "admin – Admin", "neu – Standard", "(has to set a password)",
                 'aria-label="Edit user “neu”"', "Really delete user", '<label for="rolle">Role</label>', ">Read only</option>"]:
        assert text in benutzer, text
    # "Rolle" of an account is a role, never a roll of filament
    assert ">Roll<" not in benutzer
    assert '<label for="rolle">Rolle</label>' in seite(admin, "/einstellungen/benutzer", "de")

    bearbeiten = seite(admin, "/einstellungen/benutzer/2/bearbeiten")
    for text in ["<h1>Edit user</h1>", "← Users", "Reset password", "at the next sign-in neu has to set a password of their own.",
                 # replacing a password cannot be undone, so it asks first (E-248)
                 'data-rueckfrage="Reset the password of “neu”? The previous password is no longer valid afterwards."']:
        assert text in bearbeiten, text

    sitzungen = seite(admin, "/einstellungen/sitzungen")
    # signing out a session is a word - the same as in the menu (E-253)
    for text in ["<h1>Sessions</h1>", "Signed in since", 'data-rueckfrage="Really sign out this session?"',
                 '<button type="submit">Sign out</button>']:
        assert text in sitzungen, text
    assert re.search(r">\s*active\s*<", sitzungen)

    neu = zweiter_browser(admin)
    login = seite(neu, "/anmelden")
    assert "<h1>Sign in</h1>" in login and ">Password<" in login
    anmelden(neu, NEUES_KONTO)
    setzen = seite(neu, "/passwort-setzen")
    assert "<h1>Set a new password</h1>" in setzen and ">Set password</button>" in setzen
