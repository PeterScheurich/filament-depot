"""Directory of the connectors another module can hand data to.

Used by the mail inbox (app/modules/mail_posteingang), which passes mails
it found to the connector chosen in a rule. A new connector that should be
selectable there is added to the three dictionaries below.
"""

from __future__ import annotations

from app.core.sprache import tk
from app.modules.konnektoren import bambu_bestellmail

# The one page on which the positions of every connector are worked
# through (E-240). Whoever hands data to a connector leads there afterwards.
POSITIONEN_SEITE = "/wareneingang/positionen"

KONNEKTOREN_FUER_POSTEINGANG = {bambu_bestellmail.name: bambu_bestellmail}
# Readable name of every connector for the pages of the mail inbox, as a
# key of the text files (translated where it is shown). A small mapping of
# its own instead of a label at the connector, as long as there is only
# this one.
KONNEKTOR_LABELS = {"bambu_bestellmail": tk("modul.konnektoren.verzeichnis.bambu_label")}
# Short hint per connector in the form of a rule (E-198, E-244; Peter,
# 2026-11-27: the challenge is assigning a connector to the right source
# of data), also as a key of the text files. Helps with the choice, but
# does not replace the proposed rule template per connector (O-64).
KONNEKTOR_HINWEISE = {"bambu_bestellmail": tk("modul.konnektoren.verzeichnis.bambu_hinweis")}
