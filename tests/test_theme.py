import re

import pytest
from PySide6.QtGui import QColor

from launcher.ui.theme import ACCENTS, set_accent, style_sheet


@pytest.mark.parametrize("name", ACCENTS)
def test_every_color_is_readable_and_complete(name):
    set_accent(name)
    # Nessun segnaposto rimasto: Qt ignorerebbe la regola senza avvisare.
    assert not re.search(r"\b(ACCENT|ON_ACCENT|HOVER|FOCUS)\b", style_sheet())
    chosen = ACCENTS[name]
    assert chosen.focus_on_color != chosen.color
    # Contrasto del testo nero, con la formula delle linee guida WCAG.
    channels = [value / 255 for value in QColor(chosen.hover).getRgb()[:3]]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    luminance = 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
    assert (luminance + 0.05) / 0.05 >= 4.5
