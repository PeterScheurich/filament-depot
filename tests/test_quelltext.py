"""Checks on the source code itself, without running the app.

They exist because of one concrete mistake (E-218): while moving a page
into its module, a function was imported under the name of a variable
that page already used locally - `x = x(...)`. Python then treats `x` as
a local variable in the whole function and fails at that line, but only
when the page is actually opened. Nothing notices before.
"""

from __future__ import annotations

import ast
import builtins
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"


def _eigene_knoten(funktion):
    """Nodes of a function without those of functions nested inside it."""
    offen = list(funktion.body)
    while offen:
        knoten = offen.pop()
        yield knoten
        if not isinstance(knoten, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            offen.extend(ast.iter_child_nodes(knoten))


def verdeckte_funktionen(quelltext: str) -> list[tuple[int, str]]:
    """(line, name) for every local variable that has the name of a
    function or class the module defines or imports at the top."""
    baum = ast.parse(quelltext)
    modul_namen = set()
    for knoten in baum.body:
        if isinstance(knoten, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            modul_namen.add(knoten.name)
        elif isinstance(knoten, (ast.Import, ast.ImportFrom)):
            modul_namen |= {(alias.asname or alias.name).split(".")[0] for alias in knoten.names}
    funde = []
    for funktion in ast.walk(baum):
        if not isinstance(funktion, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        lokal_importiert: set[str] = set()
        zugewiesen: dict[str, int] = {}
        for knoten in _eigene_knoten(funktion):
            if isinstance(knoten, (ast.Import, ast.ImportFrom)):
                lokal_importiert |= {(alias.asname or alias.name).split(".")[0] for alias in knoten.names}
            elif isinstance(knoten, ast.Name) and isinstance(knoten.ctx, ast.Store):
                zugewiesen.setdefault(knoten.id, knoten.lineno)
        funde += [
            (zeile, name)
            for name, zeile in zugewiesen.items()
            if name in modul_namen and name not in lokal_importiert
        ]
    return sorted(funde)


def unbekannte_namen(quelltext: str) -> list[tuple[int, str]]:
    """(line, name) for every name that is used but neither defined,
    imported nor built in - it would fail with a NameError."""
    baum = ast.parse(quelltext)
    bekannt = set(dir(builtins)) | {"__file__", "__name__"}
    for knoten in ast.walk(baum):
        if isinstance(knoten, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bekannt.add(knoten.name)
        elif isinstance(knoten, (ast.Import, ast.ImportFrom)):
            bekannt |= {(alias.asname or alias.name).split(".")[0] for alias in knoten.names}
        elif isinstance(knoten, ast.Name) and isinstance(knoten.ctx, ast.Store):
            bekannt.add(knoten.id)
        elif isinstance(knoten, ast.arg):
            bekannt.add(knoten.arg)
        elif isinstance(knoten, ast.ExceptHandler) and knoten.name:
            bekannt.add(knoten.name)
    return sorted(
        (knoten.lineno, knoten.id)
        for knoten in ast.walk(baum)
        if isinstance(knoten, ast.Name) and isinstance(knoten.ctx, ast.Load) and knoten.id not in bekannt
    )


# The mistake of E-218 in miniature, plus a helper that "stayed behind".
BEISPIEL_MIT_FEHLERN = '''
from abgleich import normalisiert

def farben(material):
    normalisiert = normalisiert(material)   # hides the imported function
    return vergessen(normalisiert)          # was never brought along
'''

BEISPIEL_OHNE_FEHLER = '''
from abgleich import normalisiert as vergleichbar

def farben(material):
    from urllib.parse import quote          # a local import is fine
    normalisiert = vergleichbar(material)
    return quote(normalisiert)
'''


def test_die_pruefungen_finden_ihre_fehler():
    assert verdeckte_funktionen(BEISPIEL_MIT_FEHLERN) == [(5, "normalisiert")]
    assert unbekannte_namen(BEISPIEL_MIT_FEHLERN) == [(6, "vergessen")]
    assert verdeckte_funktionen(BEISPIEL_OHNE_FEHLER) == []
    assert unbekannte_namen(BEISPIEL_OHNE_FEHLER) == []


def test_quelltext_der_app_ist_frei_davon():
    funde = []
    for datei in sorted(APP.rglob("*.py")):
        quelltext = datei.read_text(encoding="utf-8")
        ort = datei.relative_to(APP.parent)
        funde += [
            f"{ort}:{zeile} – lokale Variable »{name}« verdeckt die gleichnamige Funktion"
            for zeile, name in verdeckte_funktionen(quelltext)
        ]
        funde += [f"{ort}:{zeile} – unbekannter Name »{name}«" for zeile, name in unbekannte_namen(quelltext)]
    assert funde == [], "\n" + "\n".join(funde)
