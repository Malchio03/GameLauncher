"""Il font dell'interfaccia, distribuito insieme al programma.

Geist è pubblicato con licenza SIL Open Font License: vedi assets/fonts/OFL.txt.
"""

from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

FONT_FAMILY = "Geist"
FONTS_DIR = Path(__file__).parent.parent / "assets" / "fonts"


def install_fonts(app: QApplication) -> None:
    """Rende Geist il font di tutta l'app, senza installarlo nel sistema."""
    for path in sorted(FONTS_DIR.glob("*.ttf")):
        if QFontDatabase.addApplicationFont(str(path)) == -1:
            # Non è grave: Qt usa al suo posto il font del sistema.
            print(f"Font non caricato: {path}")
    font = QFont(app.font())
    font.setFamily(FONT_FAMILY)
    app.setFont(font)
