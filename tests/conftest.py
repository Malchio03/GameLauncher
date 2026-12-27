import os

# Qt senza finestre visibili: va impostato prima di creare QApplication.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from launcher.i18n import set_language


@pytest.fixture(scope="session", autouse=True)
def app():
    yield QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def italian():
    """Ogni test parte in italiano, qualunque sia la lingua del computer."""
    set_language("it")
