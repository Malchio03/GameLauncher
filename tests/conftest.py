import os

# Qt senza finestre visibili: va impostato prima di creare QApplication.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from launcher.i18n import set_language
from launcher.ui.theme import set_accent


@pytest.fixture(scope="session", autouse=True)
def app():
    yield QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def italian_and_white():
    """Ogni test parte in italiano e con il colore iniziale."""
    set_language("it")
    set_accent("white")
