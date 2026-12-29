"""L'aspetto dell'app: lo sfondo, il colore d'accento e lo stile che ne dipende.

I grigi sono bianco trasparente: sul nero sono grigi normali, su uno sfondo
colorato ne prendono la tinta. Così un tema è solo uno sfondo e una stella.
Dove si sovrappongono si sommano: un bordo sopra a un pulsante è più tenue.
"""

from dataclasses import dataclass

from PySide6.QtCore import QRect
from PySide6.QtGui import QBrush, QColor, QLinearGradient


@dataclass(frozen=True)
class Accent:
    color: str  # sfondo di ciò che è acceso o scelto: sopra si scrive in nero
    focus: str  # bordo dell'elemento scelto da tastiera
    focus_on_color: str  # lo stesso bordo, sopra al colore d'accento

    @property
    def hover(self) -> str:
        return QColor(self.color).darker(118).name()


_BLUE = "#5b9dff"
DANGER = "#ff6b6b"  # le azioni che cancellano qualcosa
ACCENTS = {
    # Un bordo bianco su un pulsante bianco non si vedrebbe: qui resta blu.
    "white": Accent("#ffffff", focus=_BLUE, focus_on_color=_BLUE),
    "blue": Accent(_BLUE, focus=_BLUE, focus_on_color="#ffffff"),
    "green": Accent("#4cc38a", focus="#4cc38a", focus_on_color="#ffffff"),
    "purple": Accent("#a78bfa", focus="#a78bfa", focus_on_color="#ffffff"),
    "orange": Accent("#ff9f45", focus="#ff9f45", focus_on_color="#ffffff"),
    "red": Accent(DANGER, focus=DANGER, focus_on_color="#ffffff"),
}


@dataclass(frozen=True)
class Theme:
    colors: tuple[str, ...]  # sfumatura, dall'angolo in alto a sinistra al basso a destra
    star: str = "#ffffff"

    def background(self, area: QRect) -> QBrush:
        """Lo sfondo che riempie area, per esempio tutta la finestra."""
        gradient = QLinearGradient(area.topLeft(), area.bottomRight())
        for number, color in enumerate(self.colors):
            gradient.setColorAt(number / max(1, len(self.colors) - 1), QColor(color))
        return QBrush(gradient)


THEMES = {
    "night": Theme(("#000000",)),
    "blue": Theme(("#153a7c", "#0b2150", "#050c20"), star="#d6e6ff"),
    "graphite": Theme(("#33363d", "#1f2126", "#121316")),
    "teal": Theme(("#0f4650", "#0a2a33", "#051318"), star="#d2f5f0"),
    "purple": Theme(("#3d2470", "#231544", "#0e081d"), star="#e8dcff"),
    "sunset": Theme(("#6a2b3c", "#3a1a2e", "#140a16"), star="#ffe3cf"),
}

_theme = THEMES["night"]
_current = ACCENTS["white"]


def accent() -> Accent:
    return _current


def set_accent(name: str) -> None:
    global _current
    _current = ACCENTS[name]


def theme() -> Theme:
    return _theme


def set_theme(name: str) -> None:
    global _theme
    _theme = THEMES[name]


def white(level: int) -> QColor:
    """Bianco trasparente: 0 non si vede, 255 è pieno."""
    return QColor(255, 255, 255, level)


_STYLE = """
#content QLabel { color: rgba(255, 255, 255, 154); font-size: 13px; }
#content QLabel#heading { color: white; font-size: 22px; }
#content QLineEdit, #content QPushButton {
    background: rgba(255, 255, 255, 28); color: white; border: 1px solid rgba(255, 255, 255, 34);
    border-radius: 14px; padding: 6px 14px; font-size: 13px;
}
#content QLineEdit:focus, #content QPushButton:focus { border-color: FOCUS; }
#content QPushButton:hover { background: rgba(255, 255, 255, 44); }
#content QPushButton#back { font-size: 18px; padding: 2px 14px 5px; }
#content QPushButton#home { padding: 6px 13px; }
#content QPushButton#icon { padding: 0; border-radius: 17px; }
#content QPushButton#play { background: ACCENT; color: black; border-color: ACCENT; }
#content QPushButton#play:hover { background: HOVER; }
#content QPushButton#play:focus { border-color: ON_ACCENT; }
#content QPushButton#danger { color: DANGER; }
#content QLabel#gameName { color: white; font-size: 32px; }
#content QLabel#gameTags { font-size: 14px; }
#content QLabel#gameHours { color: white; font-size: 18px; }
#content QLabel#gameValue { color: white; }
#sidebar { background: rgba(255, 255, 255, 12); color: rgba(255, 255, 255, 200); border: none; padding: 4px 10px; font-size: 14px; }
#sidebar::item { padding: 7px 6px; border: none; }
#sidebar::item:selected { background: rgba(255, 255, 255, 27); color: white; }
#gridArea, #gridArea > QWidget > QWidget { background: transparent; }
#gridArea QScrollBar:vertical, #sidebar QScrollBar:vertical { background: transparent; width: 10px; }
#gridArea QScrollBar::handle:vertical, #sidebar QScrollBar::handle:vertical { background: rgba(255, 255, 255, 58); border-radius: 5px; min-height: 30px; }
#gridArea QScrollBar::add-line, #gridArea QScrollBar::sub-line,
#sidebar QScrollBar::add-line, #sidebar QScrollBar::sub-line { height: 0; }
#gridArea QScrollBar::add-page, #gridArea QScrollBar::sub-page,
#sidebar QScrollBar::add-page, #sidebar QScrollBar::sub-page { background: none; }
"""


# Gli avvisi e il menu sono finestre a parte: lo stile di #content non li raggiunge.
WINDOWS_STYLE = """
QMessageBox, QMenu { background: #1c1d21; }
QMessageBox QLabel { color: rgba(255, 255, 255, 190); font-size: 13px; font-weight: normal; }
QMessageBox QLabel#qt_msgbox_informativelabel { padding-bottom: 12px; }
QMessageBox QLabel#qt_msgbox_label { color: white; font-size: 16px; padding-bottom: 2px; }
QMessageBox QPushButton {
    background: #33353b; color: white; border: 1px solid #45474e;
    border-radius: 14px; padding: 6px 16px; font-size: 13px;
}
QMessageBox QPushButton:hover { background: #43454c; }
QMessageBox QPushButton:focus { border-color: FOCUS; }
QMessageBox QPushButton#danger { color: DANGER; }
QMenu { color: white; border: 1px solid #45474e; padding: 6px; font-size: 13px; }
QMenu::item { padding: 6px 18px; border-radius: 6px; }
QMenu::item:selected { background: #33353b; }
""".replace("FOCUS", _BLUE).replace("DANGER", DANGER)


def style_sheet() -> str:
    """Lo stile della finestra con il colore attuale."""
    return (
        _STYLE.replace("ON_ACCENT", _current.focus_on_color)
        .replace("ACCENT", _current.color)
        .replace("HOVER", _current.hover)
        .replace("FOCUS", _current.focus)
        .replace("DANGER", DANGER)
    )
