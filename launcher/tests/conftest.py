import os

# Qt senza finestre visibili: va impostato prima di creare QApplication.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication


@pytest.fixture(scope="session", autouse=True)
def app():
    yield QApplication.instance() or QApplication([])
