"""Animazione iniziale: un pianeta di stelle che si sparge e si dissolve.

In basso spunta il bordo di un pianeta fatto di puntini, che ruota piano con
un filo di luce sulla cresta. Poi i puntini decollano, dal centro verso i lati,
si spargono per lo schermo e svaniscono, lasciando vedere i giochi.
"""

import math
import random
from collections import defaultdict
from dataclasses import dataclass

from PySide6.QtCore import QEasingCurve, QPointF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from launcher.ui.theme import theme

DURATION_MS = 6000
SKIP_MS = 700
ROWS = 32  # stelle in profondità
COLUMNS = 60  # stelle in larghezza

CREST = 0.62  # altezza del punto più alto del pianeta, in frazione della finestra
RADIUS = 1.15  # raggio del pianeta, in larghezze della finestra
MAX_SIDE = 0.47  # angoli (in radianti) che coprono la parte visibile
MAX_DEPTH = 0.85
SPIN = 0.014  # radianti al secondo

# Le fasi dell'animazione, da 0 a 1.
SCATTER_START = 0.36
FADE_OUT_START = 0.78


@dataclass(frozen=True)
class Star:
    side: float  # angolo sul pianeta: negativo a sinistra, positivo a destra
    depth: float  # angolo sul pianeta: 0 sul bordo, cresce verso chi guarda
    target_x: float  # dove va a finire quando si sparge
    target_y: float
    delay: float  # quando decolla, rispetto alle altre
    brightness: float  # luminosità dopo essersi sparsa


class Intro(QWidget):
    """Copre la finestra, poi si toglie da sola. Un tasto o un clic la salta."""

    finished = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._progress = 0.0
        self._skipped = False
        self._stars = [
            _random_star(row, column) for row in range(ROWS) for column in range(COLUMNS)
        ]

        self._animation = QVariantAnimation(self)
        self._animation.valueChanged.connect(self._set_progress)
        self._animation.finished.connect(self._finish)

    def start(self, duration: int = DURATION_MS) -> None:
        self._skipped = False
        self.show()
        self.raise_()
        self.setFocus()
        self._animate(0.0, duration)

    def skip(self) -> None:
        """Percorre in fretta ciò che resta, senza stacchi bruschi."""
        if not self._skipped:
            self._skipped = True
            self._animate(self._progress, SKIP_MS)

    def _animate(self, start: float, duration: int) -> None:
        self._animation.stop()
        self._animation.setStartValue(start)
        self._animation.setEndValue(1.0)
        self._animation.setDuration(duration)
        self._animation.setEasingCurve(QEasingCurve.Type.Linear)
        self._animation.start()

    def keyPressEvent(self, event) -> None:
        self.skip()

    def mousePressEvent(self, event) -> None:
        self.skip()

    def _set_progress(self, progress: float) -> None:
        self._progress = progress
        self.update()

    def _finish(self) -> None:
        self.hide()
        self.finished.emit()

    def stars(self) -> list[Star]:
        return list(self._stars)

    # --- disegno ---------------------------------------------------------
    # Tutto dipende solo da _progress: nessuno stato da tenere allineato.

    def paintEvent(self, event) -> None:
        progress = self._progress
        visible = 1 - _ramp(progress, FADE_OUT_START, 1.0)

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setOpacity(visible)
        painter.fillRect(self.rect(), theme().background(self.rect()))
        painter.setOpacity(1)
        self._paint_stars(painter, _ramp(progress, 0.0, 0.14) * visible)
        title = _ramp(progress, 0.08, 0.22) * (1 - _ramp(progress, 0.6, 0.8))
        self._paint_title(painter, title)

    def _paint_stars(self, painter: QPainter, visible: float) -> None:
        # Disegnare migliaia di punti uno a uno è lento: si raggruppano quelli
        # con stessa dimensione e luminosità e si disegna ogni gruppo insieme.
        groups: dict[tuple[int, int], list[QPointF]] = defaultdict(list)
        for star in self._stars:
            x, y, size, alpha = self._place(star)
            level = round(alpha * visible * 16)
            if level:
                groups[round(size * 2), level].append(QPointF(x, y))

        for (half_pixels, level), points in groups.items():
            color = QColor(theme().star)
            color.setAlpha(min(255, level * 16))
            painter.setPen(
                QPen(color, half_pixels / 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            )
            painter.drawPoints(points)

    def _place(self, star: Star) -> tuple[float, float, float, float]:
        """Posizione, dimensione e luminosità di una stella in questo istante."""
        width, height = self.width(), self.height()

        # Sul pianeta: un punto di una sfera, che ruota verso chi guarda.
        depth = star.depth + SPIN * self._progress * DURATION_MS / 1000
        radius = width * RADIUS
        ground_x = width / 2 + radius * math.sin(star.side)
        ground_y = height * CREST + radius * (1 - math.cos(star.side) * math.cos(depth))

        # Luce tenue ovunque, più viva sulla cresta al centro, come un'alba.
        near = max(0.0, min(1.0, depth / MAX_DEPTH))
        dawn = math.exp(-((star.side / 0.2) ** 2) - depth * 6)
        ground_alpha = min(1.0, 0.16 + 0.45 * near + 0.9 * dawn)
        ground_alpha *= _ramp(depth, 0.0, 0.03)  # dietro il bordo non si vede

        # Verso il cielo: ogni stella parte con il proprio ritardo.
        start = SCATTER_START + star.delay
        moved = _ramp(self._progress, start, start + 0.34)
        x = ground_x + (width * star.target_x - ground_x) * moved
        y = ground_y + (height * star.target_y - ground_y) * moved
        alpha = ground_alpha + (star.brightness - ground_alpha) * moved
        return x, y, 1.2 + 1.4 * near + 0.7 * dawn, alpha

    def _paint_title(self, painter: QPainter, alpha: float) -> None:
        font = QFont()
        font.setPixelSize(max(22, self.width() // 26))
        font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 120)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 255, round(255 * alpha)))
        area = self.rect()
        area.setHeight(round(self.height() * CREST))
        painter.drawText(area, Qt.AlignmentFlag.AlignCenter, "GAME LAUNCHER")


def _random_star(row: int, column: int) -> Star:
    # Una griglia irregolare: del tutto a caso si formerebbero grumi e buchi.
    side = MAX_SIDE * (2 * (column + random.random()) / COLUMNS - 1)
    # Più fitte sul bordo; alcune partono da dietro e spuntano con la rotazione.
    depth = -0.08 + (MAX_DEPTH + 0.08) * ((row + random.random()) / ROWS) ** 1.5
    return Star(
        side=side,
        depth=depth,
        target_x=random.uniform(-0.05, 1.05),
        target_y=random.uniform(-0.05, 1.05),
        # Il decollo parte dal centro e si propaga verso i lati.
        delay=0.09 * abs(side) / MAX_SIDE + random.uniform(0, 0.03),
        brightness=random.uniform(0.25, 1.0),
    )


def _ramp(value: float, start: float, end: float) -> float:
    """Sale da 0 a 1 mentre value va da start a end, con bordi morbidi."""
    t = max(0.0, min(1.0, (value - start) / (end - start)))
    return t * t * (3 - 2 * t)
