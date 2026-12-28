"""I comandi in basso: il tasto disegnato e, accanto, che cosa fa."""

from dataclasses import dataclass
from enum import Enum, auto

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from launcher.i18n import tr
from launcher.ui.theme import white

KEY_HEIGHT = 24
KEY_GAP = 4  # tra due tasti dello stesso comando
ACTION_GAP = 8  # tra il tasto e che cosa fa
HINT_GAP = 24  # tra un comando e l'altro
MARGIN = 24

KEY_COLOR = QColor("white")
KEY_BACKGROUND = white(38)
KEY_BORDER = white(61)
ACTION_COLOR = white(154)


class Key(Enum):
    LEFT = auto()
    RIGHT = auto()
    UP = auto()
    DOWN = auto()
    ENTER = auto()
    RIGHT_CLICK = auto()
    ESCAPE = auto()
    DETAILS = auto()


LETTERS = {Key.ESCAPE: "Esc", Key.DETAILS: "I"}
ARROW_ANGLES = {Key.RIGHT: 0, Key.DOWN: 90, Key.LEFT: 180, Key.UP: 270}


@dataclass(frozen=True)
class Hint:
    keys: tuple[Key, ...]
    action: str


class KeyHints(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._hints: list[Hint] = []
        self.setFixedHeight(KEY_HEIGHT + 2)  # il bordo non deve essere tagliato

    def set_hints(self, hints: list[Hint]) -> None:
        self._hints = list(hints)
        # I tasti sono disegni: chi usa un lettore di schermo ha bisogno del testo.
        self.setAccessibleName(
            ", ".join(
                f"{' '.join(_key_name(key) for key in hint.keys)}: {hint.action}"
                for hint in self._hints
            )
        )
        self.updateGeometry()
        self.update()

    def hints(self) -> list[Hint]:
        return list(self._hints)

    def sizeHint(self) -> QSize:
        return QSize(self._content_width() + 2 * MARGIN, self.height())

    def _content_width(self) -> int:
        widths = [_hint_width(hint) for hint in self._hints]
        return sum(widths) + HINT_GAP * max(0, len(widths) - 1)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        x = self.width() - MARGIN - self._content_width()  # allineati a destra
        for hint in self._hints:
            for key in hint.keys:
                area = QRectF(x + 0.5, 1.5, _key_width(key) - 1, KEY_HEIGHT - 1)
                _paint_key(painter, key, area)
                x += _key_width(key) + KEY_GAP
            x += ACTION_GAP - KEY_GAP
            width = QFontMetrics(_font(13)).horizontalAdvance(hint.action)
            painter.setFont(_font(13))
            painter.setPen(ACTION_COLOR)
            painter.drawText(
                QRectF(x, 0, width + 2, self.height()),
                Qt.AlignmentFlag.AlignVCenter,
                hint.action,
            )
            x += width + HINT_GAP


def _key_name(key: Key) -> str:
    return {
        Key.LEFT: "←",
        Key.RIGHT: "→",
        Key.UP: "↑",
        Key.DOWN: "↓",
        Key.ENTER: tr("Invio"),
        Key.RIGHT_CLICK: tr("Tasto destro"),
        **LETTERS,
    }[key]


def _key_width(key: Key) -> int:
    return {Key.ENTER: 32, Key.ESCAPE: 36}.get(key, KEY_HEIGHT)


def _hint_width(hint: Hint) -> int:
    keys = sum(map(_key_width, hint.keys)) + KEY_GAP * (len(hint.keys) - 1)
    return keys + ACTION_GAP + QFontMetrics(_font(13)).horizontalAdvance(hint.action)


def _paint_key(painter: QPainter, key: Key, area: QRectF) -> None:
    painter.save()
    if key is not Key.RIGHT_CLICK:  # il mouse non è un tasto: niente riquadro
        painter.setPen(QPen(KEY_BORDER, 1))
        painter.setBrush(KEY_BACKGROUND)
        painter.drawRoundedRect(area, 5, 5)
        painter.setBrush(Qt.BrushStyle.NoBrush)

    pen = QPen(KEY_COLOR, 1.5)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    if key in LETTERS:
        painter.setFont(_font(11, bold=True))
        painter.drawText(area, Qt.AlignmentFlag.AlignCenter, LETTERS[key])
    else:
        painter.translate(area.center())  # da qui (0, 0) è il centro del tasto
        if key is Key.ENTER:
            painter.drawPolyline([QPointF(6, -5), QPointF(6, 2), QPointF(-6, 2)])
            painter.drawPolyline([QPointF(-2.5, -1.5), QPointF(-6, 2), QPointF(-2.5, 5.5)])
        elif key is Key.RIGHT_CLICK:
            _paint_mouse(painter)
        else:
            painter.rotate(ARROW_ANGLES[key])  # un solo disegno per le quattro frecce
            painter.drawLine(QPointF(-5, 0), QPointF(5, 0))
            painter.drawPolyline([QPointF(1.5, -3.5), QPointF(5, 0), QPointF(1.5, 3.5)])
    painter.restore()


def _paint_mouse(painter: QPainter) -> None:
    """Un mouse con il pulsante destro colorato."""
    body = QPainterPath()
    body.addRoundedRect(QRectF(-7.5, -10.5, 15, 21), 7.5, 7.5)
    right_button = QPainterPath()
    right_button.addRect(QRectF(0, -10.5, 7.5, 9))
    painter.fillPath(body, KEY_BACKGROUND)
    painter.fillPath(body.intersected(right_button), KEY_COLOR)
    painter.setPen(QPen(QColor("#b0b0b0"), 1.3))  # pieno: passa anche sul bianco
    painter.drawPath(body)
    painter.drawLine(QPointF(-7.5, -1.5), QPointF(7.5, -1.5))
    painter.drawLine(QPointF(0, -10.5), QPointF(0, -1.5))


def _font(pixels: int, bold: bool = False) -> QFont:
    font = QFont()
    font.setPixelSize(pixels)
    font.setBold(bold)
    return font
