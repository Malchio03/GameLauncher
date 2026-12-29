"""L'icona del programma e quelle disegnate, che il font non contiene."""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap

# Da qui e non da __main__.py: nel programma per Windows quel file viene spostato.
APP_ICON = Path(__file__).parent.parent / "assets" / "icon.ico"
SIZE = 72  # più grande di come si vede, così resta nitida su ogni schermo


def _icon(draw: Callable[[QPainter], None], color: str = "white") -> QIcon:
    pixmap = QPixmap(SIZE, SIZE)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(SIZE / 18, SIZE / 18)  # le coordinate sotto vanno da 0 a 18
    pen = QPen(QColor(color), 1.6)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    draw(painter)
    painter.end()
    return QIcon(pixmap)


def home_icon() -> QIcon:
    def draw(painter: QPainter) -> None:
        painter.drawPolyline([QPointF(2, 9), QPointF(9, 2.5), QPointF(16, 9)])  # tetto
        painter.drawPolyline(  # muri
            [QPointF(4, 7.5), QPointF(4, 15.5), QPointF(14, 15.5), QPointF(14, 7.5)]
        )

    return _icon(draw)


def details_icon() -> QIcon:
    """Una "i" dentro a un cerchio."""

    def draw(painter: QPainter) -> None:
        painter.drawEllipse(QRectF(2, 2, 14, 14))
        painter.drawPoint(QPointF(9, 5.8))
        painter.drawLine(QPointF(9, 8.6), QPointF(9, 12.4))

    return _icon(draw)


def download_icon(dot: str | None = None) -> QIcon:
    """Una freccia verso il basso; dot è il colore del punto che avvisa, se serve."""

    def draw(painter: QPainter) -> None:
        painter.drawLine(QPointF(9, 2.5), QPointF(9, 11))
        painter.drawPolyline([QPointF(5.5, 7.5), QPointF(9, 11), QPointF(12.5, 7.5)])
        painter.drawPolyline(  # vassoio
            [QPointF(2.5, 11.5), QPointF(2.5, 15.5), QPointF(15.5, 15.5), QPointF(15.5, 11.5)]
        )
        if dot:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(dot))
            painter.drawEllipse(QPointF(14.6, 3.4), 3, 3)

    return _icon(draw)


def trash_icon(color: str) -> QIcon:
    def draw(painter: QPainter) -> None:
        painter.drawLine(QPointF(2.5, 4.8), QPointF(15.5, 4.8))  # coperchio
        painter.drawPolyline(  # maniglia
            [QPointF(6.5, 4.8), QPointF(6.5, 2.2), QPointF(11.5, 2.2), QPointF(11.5, 4.8)]
        )
        painter.drawPolyline(  # secchio
            [QPointF(4, 4.8), QPointF(4.8, 15.8), QPointF(13.2, 15.8), QPointF(14, 4.8)]
        )
        painter.drawLine(QPointF(7.4, 8), QPointF(7.4, 12.6))
        painter.drawLine(QPointF(10.6, 8), QPointF(10.6, 12.6))

    return _icon(draw, color)
