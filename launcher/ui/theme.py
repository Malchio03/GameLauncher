"""Il colore d'accento e lo stile che ne dipende."""

from dataclasses import dataclass

from PySide6.QtGui import QColor


@dataclass(frozen=True)
class Accent:
    color: str  # sfondo di ciò che è acceso o scelto: sopra si scrive in nero
    focus: str  # bordo dell'elemento scelto da tastiera
    focus_on_color: str  # lo stesso bordo, sopra al colore d'accento

    @property
    def hover(self) -> str:
        return QColor(self.color).darker(118).name()


_BLUE = "#5b9dff"
ACCENTS = {
    # Un bordo bianco su un pulsante bianco non si vedrebbe: qui resta blu.
    "white": Accent("#ffffff", focus=_BLUE, focus_on_color=_BLUE),
    "blue": Accent(_BLUE, focus=_BLUE, focus_on_color="#ffffff"),
    "green": Accent("#4cc38a", focus="#4cc38a", focus_on_color="#ffffff"),
    "purple": Accent("#a78bfa", focus="#a78bfa", focus_on_color="#ffffff"),
    "orange": Accent("#ff9f45", focus="#ff9f45", focus_on_color="#ffffff"),
    "red": Accent("#ff6b6b", focus="#ff6b6b", focus_on_color="#ffffff"),
}

_current = ACCENTS["white"]


def accent() -> Accent:
    return _current


def set_accent(name: str) -> None:
    global _current
    _current = ACCENTS[name]


_STYLE = """
#content { background: black; }
#content QLabel { color: #9a9a9a; font-size: 13px; }
#content QLabel#heading { color: white; font-size: 22px; }
#content QLineEdit, #content QPushButton {
    background: #1c1c1c; color: white; border: 1px solid #3a3a3a;
    border-radius: 14px; padding: 6px 14px; font-size: 13px;
}
#content QLineEdit:focus, #content QPushButton:focus { border-color: FOCUS; }
#content QPushButton:hover { background: #2c2c2c; }
#content QPushButton#back { font-size: 18px; padding: 2px 14px 5px; }
#content QPushButton#home { padding: 6px 13px; }
#content QPushButton#play { background: ACCENT; color: black; border-color: ACCENT; }
#content QPushButton#play:hover { background: HOVER; }
#content QPushButton#play:focus { border-color: ON_ACCENT; }
#content QLabel#gameName { color: white; font-size: 32px; }
#content QLabel#gameTags { font-size: 14px; }
#content QLabel#gameHours { color: white; font-size: 18px; }
#content QLabel#gameValue { color: white; }
#sidebar { background: #0c0c0c; color: #c8c8c8; border: none; padding: 4px 10px; font-size: 14px; }
#sidebar::item { padding: 7px 6px; border: none; }
#sidebar::item:selected { background: #262626; color: white; }
#gridArea, #gridArea > QWidget > QWidget { background: black; }
#gridArea QScrollBar:vertical, #sidebar QScrollBar:vertical { background: black; width: 10px; }
#gridArea QScrollBar::handle:vertical, #sidebar QScrollBar::handle:vertical { background: #3a3a3a; border-radius: 5px; min-height: 30px; }
#gridArea QScrollBar::add-line, #gridArea QScrollBar::sub-line,
#sidebar QScrollBar::add-line, #sidebar QScrollBar::sub-line { height: 0; }
#gridArea QScrollBar::add-page, #gridArea QScrollBar::sub-page,
#sidebar QScrollBar::add-page, #sidebar QScrollBar::sub-page { background: none; }
"""


def style_sheet() -> str:
    """Lo stile della finestra con il colore attuale."""
    return (
        _STYLE.replace("ON_ACCENT", _current.focus_on_color)
        .replace("ACCENT", _current.color)
        .replace("HOVER", _current.hover)
        .replace("FOCUS", _current.focus)
    )
