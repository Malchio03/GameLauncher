"""Disegna l'icona del programma: python tools/make_icon.py

Serve solo a chi vuole cambiarla: il risultato è già nel repository.
"""

import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen, QPolygonF

ROOT = Path(__file__).parent.parent
SIZES = (16, 24, 32, 48, 64, 128, 256)  # quelle che usa Windows

BACKGROUND = QColor("#0a0a0a")
FRONT = QColor("#f4f4f2")
SIDE = QColor("#8c8c8a")
BORDER = QColor(255, 255, 255, 46)  # stacca l'icona dalla barra scura di Windows

# Tre copertine, come nel carosello. Le coordinate vanno da 0 a 1.
FRONT_COVER = [(0.33, 0.2), (0.67, 0.2), (0.67, 0.8), (0.33, 0.8)]
LEFT_COVER = [(0.11, 0.34), (0.28, 0.26), (0.28, 0.74), (0.11, 0.66)]
RIGHT_COVER = [(1 - x, y) for x, y in LEFT_COVER]


def draw(size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    line = max(1.0, size * 0.01)
    painter.setPen(QPen(BORDER, line))
    painter.setBrush(BACKGROUND)
    # Il tratto è centrato sul bordo: metà spessore in dentro, o verrebbe tagliato.
    tile = QRectF(0, 0, size, size).adjusted(line / 2, line / 2, -line / 2, -line / 2)
    painter.drawRoundedRect(tile, size * 0.2, size * 0.2)

    painter.setPen(Qt.PenStyle.NoPen)
    for cover, color in ((LEFT_COVER, SIDE), (RIGHT_COVER, SIDE), (FRONT_COVER, FRONT)):
        painter.setBrush(color)
        # Gli angoli cadono su pixel interi: da piccola l'icona resta nitida.
        corners = [QPointF(round(x * size), round(y * size)) for x, y in cover]
        painter.drawPolygon(QPolygonF(corners))
    painter.end()
    return image


def png(image: QImage) -> bytes:
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data().data())


def ico(images: list[bytes]) -> bytes:
    """Un file .ico: intestazione, indice con una voce per misura, immagini."""
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = len(header) + 16 * len(images)
    index = b""
    for size, data in zip(SIZES, images, strict=True):
        side = size % 256  # nel formato .ico, 256 si scrive 0
        index += struct.pack("<BBBBHHII", side, side, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    return header + index + b"".join(images)


if __name__ == "__main__":
    app = QGuiApplication(sys.argv)
    images = [png(draw(size)) for size in SIZES]
    (ROOT / "launcher/assets/icon.ico").write_bytes(ico(images))
    (ROOT / "docs/icon.png").write_bytes(images[-1])
