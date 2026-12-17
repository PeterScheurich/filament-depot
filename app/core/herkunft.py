"""Protection against forms sent by a foreign web page (CSRF, E-234).

Any web page a person visits can make the browser send a form to this
app - "delete roll 5", for example. That works even without a login,
because the request comes from the person's own browser inside the home
network. The browser, however, always says where such a request comes
from, and a web page cannot forge that. So every request that changes
something is only carried out when it comes from a page of this app.

Programs that are not browsers (scripts, later Home Assistant with an API
token) send no such information and are not affected: this attack needs
a browser.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from fastapi import HTTPException, Request

# Reading never changes anything in this app; only these methods do.
AENDERNDE_METHODEN = {"POST", "PUT", "PATCH", "DELETE"}


class FremdeHerkunft(HTTPException):
    """A changing request that did not come from a page of this app."""


def kommt_von_fremder_seite(request: Request) -> bool:
    if request.method not in AENDERNDE_METHODEN:
        return False

    # 1. "Sec-Fetch-Site": the browser's own verdict. Sent by every current
    #    browser, but only over https or to localhost. It does not depend
    #    on how a reverse proxy passes the address on.
    #    "same-origin" = a page of this app, "none" = the person themself
    #    (address bar, bookmark). Everything else - also "same-site", i.e.
    #    another app under the same domain - is foreign.
    urteil = request.headers.get("sec-fetch-site")
    if urteil is not None:
        return urteil.strip().lower() not in ("same-origin", "none")

    # 2. "Origin": the address of the sending page. Used where the browser
    #    sends no verdict: plain http in the home network, older browsers.
    #    Compared with the address this app was called by; behind a reverse
    #    proxy that is the forwarded host name.
    herkunft = request.headers.get("origin")
    if herkunft is None:
        return False  # not a browser, see above
    eigene = {request.headers.get("host", "").strip().lower()}
    for name in request.headers.get("x-forwarded-host", "").split(","):
        eigene.add(name.strip().lower())
    eigene.discard("")
    # "null" (hidden origin, e.g. a local file) has no host: foreign.
    absender = urlsplit(herkunft).netloc.lower()
    return not absender or absender not in eigene
