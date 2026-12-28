from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPixmap, QTransform

from launcher.models import Game

COVER_SIZE = QSize(600, 900)
REFLECTION_GAP = 8
REFLECTION_HEIGHT = 380

def cover_pixmap(game: Game) -> QPixmap:
    image = QPixmap(game.cover) if game.cover else QPixmap()
    if image.isNull():  # nessuna copertina, file spostato o non leggibile
        return _placeholder(game.name)
    
    # riempie tutto il riquadro e ritaglia al centro ciò che avanza
    scaled = image.scaled(
        COVER_SIZE,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )

    crop = QRect(0, 0, COVER_SIZE.width(), COVER_SIZE.height())
    crop.moveCenter(scaled.rect().center())
    return scaled.copy(crop)

def cover_with_reflection(game: Game) -> QPixmap:
    """Copertina e riflesso in una sola immagine, così ruotano insieme"""
    cover = cover_pixmap(game)
    width, height = COVER_SIZE.width(), COVER_SIZE.height()
    floor = height + REFLECTION_GAP # floor rappresenta la coordinata verticale in cui inizierà il riflesso

    result = QPixmap(width, floor + REFLECTION_HEIGHT)
    result.fill(Qt.GlobalColor.transparent)  # dietro si vede lo sfondo del tema

    painter = QPainter(result)  # QPainter è uno strumento di Qt che permette di disegnare su un'immagine
    painter.drawPixmap(0, 0, cover)
    painter.drawPixmap(0, floor, cover.transformed(QTransform().scale(1, -1)))   

    fade = QLinearGradient(0, floor, 0, floor + REFLECTION_HEIGHT) # crea una sfumatura lineare verticale

    fade.setColorAt(0, QColor(0, 0, 0, 90))
    fade.setColorAt(1, QColor(0, 0, 0, 0))

    # DestinationIn tiene il riflesso ma gli dà la trasparenza del gradiente
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
    painter.fillRect(0, floor, width, REFLECTION_HEIGHT, fade)
    painter.end()
    return result

def _placeholder(name: str) -> QPixmap:
    pixmap = QPixmap(COVER_SIZE)
    hue = sum(map(ord, name)) % 360 # questa istruzione calcola un colore partendo dal nome del gioco
    gradient = QLinearGradient(0, 0, COVER_SIZE.width(), COVER_SIZE.height())
    gradient.setColorAt(0, QColor.fromHsv(hue, 130, 130))
    gradient.setColorAt(1, QColor.fromHsv(hue, 160, 45))

    painter = QPainter(pixmap)
    painter.fillRect(pixmap.rect(), gradient)
    font = QFont()
    font.setPixelSize(64)
    font.setBold(True)
    painter.setFont(font)
    painter.setPen(QColor("white"))
    painter.drawText(
        pixmap.rect().adjusted(40, 40, -40, -40),
        Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
        name,
    )
    painter.end()
    return pixmap