from PySide6.QtGui import QFontDatabase, QFontInfo
from PySide6.QtWidgets import QApplication

from launcher.ui.fonts import FONT_FAMILY, FONTS_DIR, install_fonts


def test_bundled_font_is_used_and_has_its_license():
    app = QApplication.instance()
    original = app.font()
    try:
        install_fonts(app)
        assert FONT_FAMILY in QFontDatabase.families()
        assert QFontInfo(app.font()).family() == FONT_FAMILY
    finally:
        app.setFont(original)
    assert "SIL OPEN FONT LICENSE" in (FONTS_DIR / "OFL.txt").read_text().upper()
