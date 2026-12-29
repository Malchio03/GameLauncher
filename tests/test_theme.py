import re

import pytest
from PySide6.QtGui import QColor

from launcher.ui.theme import ACCENTS, THEMES, WINDOWS_STYLE, set_accent, style_sheet, white


@pytest.mark.parametrize("name", ACCENTS)
def test_every_color_is_readable_and_complete(name):
    set_accent(name)
    # Nessun segnaposto rimasto: Qt ignorerebbe la regola senza avvisare.
    assert not re.search(r"\b(ACCENT|ON_ACCENT|HOVER|FOCUS|DANGER)\b", style_sheet() + WINDOWS_STYLE)
    chosen = ACCENTS[name]
    assert chosen.focus_on_color != chosen.color
    assert contrast("#000000", chosen.hover) >= 4.5


@pytest.mark.parametrize("name", THEMES)
def test_gray_text_is_readable_on_every_background(name):
    for color in THEMES[name].colors:
        back, gray = QColor(color).getRgb()[:3], white(154)
        mixed = [round(b + (255 - b) * gray.alphaF()) for b in back]
        assert contrast(QColor(*mixed), color) >= 4.5


def contrast(first, second) -> float:
    """Il contrasto tra due colori, con la formula delle linee guida WCAG."""
    dark, light = sorted(map(luminance, (first, second)))
    return (light + 0.05) / (dark + 0.05)


def luminance(color) -> float:
    channels = [value / 255 for value in QColor(color).getRgb()[:3]]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
