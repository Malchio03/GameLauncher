import ast
import re
from pathlib import Path

import pytest
from PySide6.QtCore import QLocale

import launcher
from launcher import i18n
from launcher.i18n import set_language, tr


def translated_texts():
    """Tutti i testi scritti come tr("…") nel programma."""
    texts = set()
    for path in Path(launcher.__path__[0]).rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "tr":
                texts.add(ast.literal_eval(node.args[0]))
    return texts


def test_every_text_has_a_translation_and_none_is_left_over():
    assert translated_texts() == set(i18n._ENGLISH)


def test_translations_keep_the_same_placeholders():
    for italian, english in i18n._ENGLISH.items():
        assert set(re.findall(r"{\w+}", italian)) == set(re.findall(r"{\w+}", english))


def test_values_are_inserted_after_translating():
    assert tr("Importa ({count})", count=3) == "Importa (3)"
    set_language("en")
    assert tr("Importa ({count})", count=3) == "Import (3)"
    # Un nome con le parentesi graffe non deve essere scambiato per un segnaposto.
    assert tr("Impossibile avviare {name}", name="{x}") == "Could not start {x}"


@pytest.mark.parametrize(
    ("system", "expected"),
    [(["it-IT", "en"], "Nome"), (["en-US", "it"], "Name"), (["fr-FR"], "Name"), ([], "Name")],
)
@pytest.mark.parametrize("choice", ["auto", "sconosciuta"])
def test_automatic_follows_the_system(monkeypatch, system, expected, choice):
    monkeypatch.setattr(QLocale, "uiLanguages", lambda self: system)
    set_language(choice)
    assert tr("Nome") == expected
