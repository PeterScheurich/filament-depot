"""QR code generation for the roll view (E-85).

Independent of the label printing with QR code planned for later
(A-20/E-07): here the only point is to open a roll quickly on another
device - e.g. when the entry was made on a PC/tablet without NFC and the
NFC tag is then to be written with a smartphone.
"""

from __future__ import annotations

import io

import qrcode
import qrcode.image.svg


def erzeuge_qr_svg(inhalt: str) -> str:
    """Returns the QR code for `inhalt` as inline SVG markup (scalable,
    no Pillow/raster image needed)."""
    bild = qrcode.make(inhalt, image_factory=qrcode.image.svg.SvgPathImage, box_size=8)
    puffer = io.BytesIO()
    bild.save(puffer)
    return puffer.getvalue().decode("utf-8")
