"""Password hashing without an additional dependency - `hashlib.scrypt`
is part of the Python standard library and robust enough for this
purpose (E-137). Deliberately still without complexity requirements
(length, special characters, digits) - Peter will discuss that
separately later, probably as its own admin-configurable field.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

_N = 2**14
_R = 8
_P = 1
_SCHLUESSELLAENGE = 32


def passwort_hashen(klartext: str) -> str:
    """Salt + hash as one text field, format `salt$hash` (both hex)."""
    salt = secrets.token_bytes(16)
    hash_wert = hashlib.scrypt(
        klartext.encode("utf-8"), salt=salt, n=_N, r=_R, p=_P, dklen=_SCHLUESSELLAENGE
    )
    return f"{salt.hex()}${hash_wert.hex()}"


def passwort_pruefen(klartext: str, gespeicherter_hash: str) -> bool:
    """Constant-time comparison, so that the response time does not give
    away the result. A malformed stored hash counts as "wrong", not as an
    error - this can happen with a damaged/old row."""
    try:
        salt_hex, hash_hex = gespeicherter_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        erwarteter_hash = bytes.fromhex(hash_hex)
    except ValueError:
        return False
    berechneter_hash = hashlib.scrypt(
        klartext.encode("utf-8"), salt=salt, n=_N, r=_R, p=_P, dklen=len(erwarteter_hash)
    )
    return hmac.compare_digest(berechneter_hash, erwarteter_hash)
