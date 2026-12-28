import os

# Qt senza finestre visibili: va impostato prima di creare QApplication.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from launcher.i18n import set_language
from launcher.ui.theme import set_accent, set_theme


@pytest.fixture(scope="session", autouse=True)
def app():
    yield QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def initial_look():
    """Ogni test parte in italiano e con l'aspetto iniziale."""
    set_language("it")
    set_accent("white")
    set_theme("night")
