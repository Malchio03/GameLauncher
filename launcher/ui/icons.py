"""L'icona del programma e quelle disegnate, che il font non contiene."""

from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap

# Da qui e non da __main__.py: nel programma per Windows quel file viene spostato.
APP_ICON = Path(__file__).parent.parent / "assets" / "icon.ico"
SIZE = 72  # più grande di come si vede, così resta nitida su ogni schermo


def home_icon() -> QIcon:
    pixmap = QPixmap(SIZE, SIZE)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(SIZE / 18, SIZE / 18)  # le coordinate sotto vanno da 0 a 18
    pen = QPen(QColor("white"), 1.6)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.drawPolyline([QPointF(2, 9), QPointF(9, 2.5), QPointF(16, 9)])  # tetto
    painter.drawPolyline(  # muri
        [QPointF(4, 7.5), QPointF(4, 15.5), QPointF(14, 15.5), QPointF(14, 7.5)]
    )
    painter.end()
    return QIcon(pixmap)
