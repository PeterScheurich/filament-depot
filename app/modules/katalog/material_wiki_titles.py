"""Mapping of common material abbreviations to the matching Wikipedia
article.

Plain abbreviations like "PLA" or "ABS" often hit a disambiguation page
on Wikipedia (e.g. the surname „Pla“), not the plastic (feedback
2026-11-13). Hence a fixed mapping here instead of a blind search for the
typed name - if a material is not in this list, there is rather no
suggestion than a wrong one (E-62).
"""

from __future__ import annotations

MATERIAL_WIKIPEDIA_TITLES: dict[str, str] = {
    "pla": "Polylactide",
    "petg": "Polyethylenterephthalat",
    "pet": "Polyethylenterephthalat",
    "abs": "Acrylnitril-Butadien-Styrol-Copolymere",
    "asa": "Acrylnitril-Styrol-Acrylester",
    "tpu": "Thermoplastisches Polyurethan",
    "pa": "Polyamide",
    "nylon": "Polyamide",
    "pc": "Polycarbonate",
    "pva": "Polyvinylalkohol",
    "hips": "Polystyrol#Schlagfestes_Polystyrol",
    "pp": "Polypropylen",
    "peek": "Polyetheretherketon",
    "pei": "Polyetherimide",
    "pps": "Polyphenylensulfid",
}
