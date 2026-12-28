"""Le stelle che, finita l'intro, restano a fluttuare dietro le copertine."""

import math
from collections import defaultdict

from PySide6.QtCore import QPointF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from launcher.ui.intro import Star
from launcher.ui.theme import theme

ONE_STAR_EVERY = {"many": 5, "few": 20}  # quante restano: 5 = una su cinque
BRIGHTNESS = 0.55  # 1 = luminose come nell'intro
DRIFT = 14  # ampiezza del movimento, in pixel
SPEED = 0.25


def lasting_stars(stars: list[Star], amount: str = "many") -> list[Star]:
    """Le stelle dell'intro che non svaniscono."""
    every = ONE_STAR_EVERY.get(amount)  # "none" non c'è: non ne resta nessuna
    return stars[::every] if every else []


def star_place(star: Star, number: int, seconds: float, size: QSize) -> QPointF:
    """Dov'è la stella dopo un certo tempo.

    A 0 secondi è esattamente dove l'ha lasciata l'intro, poi ci gira attorno.
    number sfasa i movimenti, così non fluttuano tutte insieme.
    """
    angle = seconds * SPEED * (0.6 + star.brightness)
    x_phase, y_phase = number * 2.4, number * 1.7
    return QPointF(
        size.width() * star.target_x
        + DRIFT * (math.sin(angle + x_phase) - math.sin(x_phase)),
        size.height() * star.target_y
        + DRIFT * (math.sin(angle * 0.8 + y_phase) - math.sin(y_phase)),
    )


def paint_stars(
    painter: QPainter,
    stars: list[Star],
    seconds: float,
    size: QSize,
    covers: QPainterPath,
) -> None:
    """Disegna le stelle ovunque tranne che sulle copertine: sembrano dietro."""
    # Come nell'intro: un solo disegno per ogni gruppo di stelle uguali.
    groups: dict[tuple[int, int], list[QPointF]] = defaultdict(list)
    for number, star in enumerate(stars):
        place = star_place(star, number, seconds, size)
        if not covers.contains(place):
            level = round(star.brightness * BRIGHTNESS * 16)
            half_pixels = round(2 * (1.2 + 1.4 * max(0.0, star.depth)))
            groups[half_pixels, level].append(place)

    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    for (half_pixels, level), places in groups.items():
        color = QColor(theme().star)
        color.setAlpha(min(255, level * 16))
        painter.setPen(
            QPen(color, half_pixels / 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        )
        painter.drawPoints(places)
