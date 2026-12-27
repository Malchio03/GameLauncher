"""Disegna l'icona del programma: python tools/make_icon.py

Serve solo a chi vuole cambiarla: il risultato è già nel repository.
"""

import math
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)

ROOT = Path(__file__).parent.parent
SIZES = (16, 24, 32, 48, 64, 128, 256)  # quelle che usa Windows
DETAILED_FROM = 48  # sotto questa misura i puntini sarebbero solo sporco

# Le coordinate vanno da 0 a 1, così il disegno vale per ogni misura.
PLANET = QPointF(0.5, 1.22)
RADIUS = 0.62
STAR = QPointF(0.5, 0.34)


def draw(size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size, size)
    detailed = size >= DETAILED_FROM

    tile = QPainterPath()
    tile.addRoundedRect(QRectF(0.02, 0.02, 0.96, 0.96), 0.22, 0.22)
    sky = QLinearGradient(0, 0, 0, 1)
    sky.setColorAt(0, QColor("#05060a"))
    sky.setColorAt(1, QColor("#1b2140"))
    painter.fillPath(tile, sky)
    painter.setClipPath(tile)

    _paint_planet(painter, detailed)
    if detailed:
        _paint_surface(painter)
    _paint_star(painter, 0.21 if detailed else 0.27)

    # Un bordo chiaro stacca l'icona dalla barra scura di Windows.
    painter.setClipping(False)
    painter.setPen(QPen(QColor(255, 255, 255, 60), 0.02))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(tile)
    painter.end()
    return image


def _paint_planet(painter: QPainter, detailed: bool) -> None:
    glow = QRadialGradient(QPointF(0.5, PLANET.y() - RADIUS), 0.42)
    glow.setColorAt(0, QColor(150, 180, 255, 150))
    glow.setColorAt(1, QColor(150, 180, 255, 0))
    painter.fillRect(QRectF(0, 0, 1, 1), glow)

    # La luce è forte al centro della cresta e svanisce verso i lati.
    light = QLinearGradient(0.02, 0, 0.98, 0)
    light.setColorAt(0, QColor(255, 255, 255, 40))
    light.setColorAt(0.5, QColor("white"))
    light.setColorAt(1, QColor(255, 255, 255, 40))
    painter.setPen(QPen(light, 0.03 if detailed else 0.085))
    painter.setBrush(QColor("#030408"))
    painter.drawEllipse(PLANET, RADIUS, RADIUS)


def _paint_surface(painter: QPainter) -> None:
    painter.setPen(Qt.PenStyle.NoPen)
    for row in range(1, 5):
        radius = RADIUS - row * 0.066
        for column in range(-6, 7):
            angle = (column + row % 2 / 2) * 0.125
            painter.setBrush(QColor(255, 255, 255, 215 - row * 38))
            painter.drawEllipse(
                PLANET + QPointF(math.sin(angle), -math.cos(angle)) * radius, 0.011, 0.011
            )


def _paint_star(painter: QPainter, length: float) -> None:
    """Una stella a quattro punte: ogni lato è una curva che rientra."""
    points = [
        STAR + QPointF(0, -length),
        STAR + QPointF(length * 0.8, 0),
        STAR + QPointF(0, length),
        STAR + QPointF(-length * 0.8, 0),
    ]
    path = QPainterPath(points[0])
    for index, point in enumerate(points):
        following = points[(index + 1) % 4]
        control = STAR + (point + following - STAR * 2) * 0.13
        path.quadTo(control, following)
    painter.fillPath(path, QColor("white"))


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
