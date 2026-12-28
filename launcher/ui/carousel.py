"""Carosello delle copertine in prospettiva, su sfondo nero."""

import math

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPixmap,
    QPolygonF,
    QTransform,
)
from PySide6.QtWidgets import QWidget

from launcher.i18n import tr
from launcher.models import Game
from launcher.ui.covers import COVER_SIZE, cover_with_reflection
from launcher.ui.intro import Star
from launcher.ui.stars import paint_stars
from launcher.ui.theme import theme, white

SIDE_ANGLE = 48  # gradi di rotazione delle copertine laterali
SIDE_SCALE = 0.78
MAX_CACHED_COVERS = 40
STARS_INTERVAL_MS = 33  # circa 30 fotogrammi al secondo


class Carousel(QWidget):
    launch_requested = Signal(object)  # gioco
    menu_requested = Signal(object, QPoint)  # gioco, posizione sullo schermo
    moved = Signal()  # è stato scelto un altro gioco

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(480, 320)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)

        self._games: list[Game] = []
        self._notes: dict[str, str] = {}
        self._to_update: set[str] = set()  # gli id dei giochi
        self._empty_message = ""
        self._index = 0
        self._position = 0.0  # può stare "tra" due giochi durante lo scorrimento
        self._wheel = 0
        self._cache: dict[Game, QPixmap] = {}
        # Copertine laterali già inclinate: (gioco, lato) -> immagine.
        self._turned_cache: dict[tuple[Game, float], QPixmap] = {}

        # Copertine e testo già disegnati: le stelle si muovono di continuo, il
        # resto no. None significa "da ridisegnare".
        self._scene: QPixmap | None = None
        self._covers_outline = QPainterPath()
        self._stars: list[Star] = []
        self._stars_seconds = 0.0
        self._stars_timer = QTimer(self)
        self._stars_timer.setInterval(STARS_INTERVAL_MS)
        self._stars_timer.timeout.connect(self._move_stars)

        self._animation = QVariantAnimation(self)
        self._animation.setDuration(280)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.valueChanged.connect(self._set_position)

    # --- contenuto -------------------------------------------------------

    def games(self) -> list[Game]:
        return list(self._games)

    def current_game(self) -> Game | None:
        return self._games[self._index] if self._games else None

    def set_games(self, games: list[Game], empty_message: str = "") -> None:
        """Sostituisce i giochi mantenendo, se possibile, quello selezionato."""
        current = self.current_game()
        self._games = list(games)
        self._empty_message = empty_message
        self._animation.stop()
        self._index = max(0, min(self._index, len(games) - 1))
        if current:
            self._index = self._index_of(current.id, default=self._index)
        self._set_position(float(self._index))
        self._announce()

    def set_to_update(self, game_ids: set[str]) -> None:
        self._to_update = game_ids
        self.redraw()

    def set_notes(self, notes: dict[str, str]) -> None:
        """Messaggi da mostrare sotto il titolo, per id del gioco."""
        self._notes = dict(notes)
        self.redraw()

    def select(self, index: int) -> None:
        index = max(0, min(index, len(self._games) - 1))
        if not self._games or index == self._index:
            return
        self._index = index
        self._animation.stop()
        self._animation.setStartValue(self._position)
        self._animation.setEndValue(float(index))
        self._animation.start()
        self._announce()
        self.moved.emit()

    def select_game(self, game_id: str) -> None:
        self.select(self._index_of(game_id, default=self._index))

    def _index_of(self, game_id: str, default: int) -> int:
        return next(
            (i for i, game in enumerate(self._games) if game.id == game_id), default
        )

    def _set_position(self, position: float) -> None:
        self._position = position
        self.redraw()

    def _announce(self) -> None:
        game = self.current_game()
        self.setAccessibleName(game.name if game else self._empty_message)

    # --- stelle ----------------------------------------------------------

    def set_stars(self, stars: list[Star]) -> None:
        """Mostra le stelle, ferme finché non si chiama float_stars()."""
        self._stars = list(stars)
        self._stars_seconds = 0.0
        self.update()

    def float_stars(self) -> None:
        self._stars_timer.start()

    def _move_stars(self) -> None:
        # Mentre si gioca la finestra non è attiva: le stelle si fermano, per non
        # togliere risorse al gioco, e poi riprendono da dove erano. Lo stesso vale
        # quando si guarda la vista a categorie.
        if self._stars and self.isActiveWindow() and self.isVisible():
            self._stars_seconds += STARS_INTERVAL_MS / 1000
            self.update()

    # --- geometria -------------------------------------------------------

    def _cover_height(self) -> float:
        return min(self.height() * 0.58, self.width() * 0.5)

    def _transform(self, index: int) -> QTransform:
        """Porta il centro della copertina (0, 0) nel punto giusto dello schermo."""
        offset = index - self._position
        turn = max(-1.0, min(offset, 1.0))  # -1 a sinistra, 0 al centro, 1 a destra
        beyond = offset - turn

        height = self._cover_height()
        # Posizioni intere: Qt copia le immagini molto più in fretta.
        x = round(self.width() / 2 + height * (turn * 0.56 + beyond * 0.2))
        y = round(self.height() * 0.08 + height / 2)
        return self._shape(turn) * QTransform.fromTranslate(x, y)

    def _shape(self, turn: float) -> QTransform:
        """Dimensione e inclinazione, senza la posizione."""
        scale = self._cover_height() / COVER_SIZE.height()
        scale *= 1 - (1 - SIDE_SCALE) * abs(turn)
        transform = QTransform()
        transform.scale(scale, scale)
        transform.rotate(-SIDE_ANGLE * turn, Qt.Axis.YAxis, 1600)
        return transform

    def _front_to_back(self) -> list[int]:
        """Gli indici visibili, dal più vicino al centro al più lontano."""
        reach = math.ceil(self.width() / 2 / (self._cover_height() * 0.2)) + 1
        first = max(0, math.floor(self._position) - reach)
        last = min(len(self._games), math.ceil(self._position) + reach + 1)
        return sorted(range(first, last), key=lambda i: abs(i - self._position))

    def index_at(self, point: QPointF) -> int | None:
        for index in self._front_to_back():
            if self._transform(index).mapToPolygon(_cover_rect()).containsPoint(
                point.toPoint(), Qt.FillRule.OddEvenFill
            ):
                return index
        return None

    # --- disegno ---------------------------------------------------------

    def paintEvent(self, event) -> None:
        ratio = self.devicePixelRatioF()
        if self._scene is None or self._scene.devicePixelRatio() != ratio:
            self._scene = QPixmap(self.size() * ratio)
            self._scene.setDevicePixelRatio(ratio)
            scene_painter = QPainter(self._scene)
            self._paint_scene(scene_painter)
            scene_painter.end()

        painter = QPainter(self)
        painter.drawPixmap(0, 0, self._scene)
        paint_stars(
            painter, self._stars, self._stars_seconds, self.size(), self._covers_outline
        )

    def redraw(self) -> None:
        self._scene = None
        self.update()

    def _background(self) -> QBrush:
        """La parte dello sfondo della finestra che sta dietro al carosello."""
        window = self.window()
        corner = self.mapTo(window, QPoint(0, 0))
        return theme().background(QRect(-corner, window.size()))

    def _paint_scene(self, painter: QPainter) -> None:
        self._covers_outline = QPainterPath()
        self._covers_outline.setFillRule(Qt.FillRule.WindingFill)
        background = self._background()
        painter.fillRect(self.rect(), background)
        if not self._games:
            painter.setPen(white(154))
            painter.setFont(_font(20))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self._empty_message)
            return

        painter.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
        )
        visible = self._front_to_back()
        for index in reversed(visible):
            game = self._games[index]
            offset = index - self._position
            transform = self._transform(index)
            self._covers_outline.addPolygon(transform.mapToPolygon(_cover_rect()))
            area = _image_rect(self._pixmap(game))
            # Il riflesso è trasparente: si nasconde ciò che c'è dietro, altrimenti
            # i riflessi delle copertine vicine si mescolerebbero.
            outline = transform.map(QPolygonF(QRectF(area)))
            painter.resetTransform()
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(background)
            painter.drawPolygon(outline)
            # Più è lontana dal centro, più sfuma nello sfondo.
            painter.setOpacity(1 - min(abs(offset) * 0.16, 0.7))
            if abs(offset) >= 1:
                side = math.copysign(1.0, offset)
                corner = self._turned_bounds(game, side).topLeft()
                place = QPoint(round(transform.dx()), round(transform.dy()))
                painter.drawPixmap(corner + place, self._turned_pixmap(game, side))
            else:
                painter.setTransform(transform)
                painter.drawPixmap(area.topLeft(), self._pixmap(game))
                painter.resetTransform()
            painter.setOpacity(1)
        self._forget_far_covers(visible)
        self._paint_caption(painter)

    def _paint_caption(self, painter: QPainter) -> None:
        game = self.current_game()
        center = Qt.AlignmentFlag.AlignCenter
        bottom = self.height()

        painter.setPen(QColor("white"))
        painter.setFont(_font(28))
        title_area = QRect(24, bottom - 92, self.width() - 48, 40)
        title = painter.fontMetrics().elidedText(
            game.name, Qt.TextElideMode.ElideRight, title_area.width()
        )
        painter.drawText(title_area, center, title)

        painter.setPen(white(154))
        painter.setFont(_font(14))
        parts = [f"{self._index + 1} / {len(self._games)}"]
        if game.id in self._to_update:
            parts.append(tr("Da aggiornare"))
        if game.favorite:
            parts.append(tr("Preferito"))
        if game.to_finish:
            parts.append(tr("Da finire"))
        parts += game.categories
        if note := self._notes.get(game.id):
            parts.append(note)
        details_area = QRect(24, bottom - 48, self.width() - 48, 24)
        details = painter.fontMetrics().elidedText(
            "  ·  ".join(parts), Qt.TextElideMode.ElideRight, details_area.width()
        )
        painter.drawText(details_area, center, details)

    def _pixmap(self, game: Game) -> QPixmap:
        # Game è immutabile, quindi può fare da chiave: se cambia la copertina
        # cambia anche la chiave e l'immagine viene ricaricata.
        if game not in self._cache:
            self._cache[game] = cover_with_reflection(game)
        return self._cache[game]

    def _turned_pixmap(self, game: Game, side: float) -> QPixmap:
        """La copertina già inclinata.

        Calcolare la prospettiva è lento, ma di lato l'inclinazione è sempre la
        stessa: basta farlo una volta e poi spostare l'immagine.
        """
        key = (game, side)
        if key not in self._turned_cache:
            bounds = self._turned_bounds(game, side)
            ratio = self.devicePixelRatioF()
            turned = QPixmap(bounds.size() * ratio)
            turned.setDevicePixelRatio(ratio)
            turned.fill(Qt.GlobalColor.transparent)
            painter = QPainter(turned)
            painter.setRenderHints(
                QPainter.RenderHint.Antialiasing
                | QPainter.RenderHint.SmoothPixmapTransform
            )
            painter.setTransform(
                self._shape(side) * QTransform.fromTranslate(-bounds.x(), -bounds.y())
            )
            image = self._pixmap(game)
            painter.drawPixmap(_image_rect(image).topLeft(), image)
            painter.end()
            self._turned_cache[key] = turned
        return self._turned_cache[key]

    def _turned_bounds(self, game: Game, side: float) -> QRect:
        return self._shape(side).mapRect(_image_rect(self._pixmap(game))).toAlignedRect()

    def resizeEvent(self, event) -> None:
        self._turned_cache.clear()  # dipendono dalla dimensione della finestra
        self._scene = None
        super().resizeEvent(event)

    def _forget_far_covers(self, visible: list[int]) -> None:
        if len(self._cache) > MAX_CACHED_COVERS:
            near = {self._games[index] for index in visible}
            self._cache = {g: image for g, image in self._cache.items() if g in near}
            self._turned_cache = {
                key: image for key, image in self._turned_cache.items() if key[0] in near
            }

    # --- comandi ---------------------------------------------------------

    def keyPressEvent(self, event) -> None:
        key = event.key()
        if key == Qt.Key.Key_Left:
            self.select(self._index - 1)
        elif key == Qt.Key.Key_Right:
            self.select(self._index + 1)
        elif key == Qt.Key.Key_Home:
            self.select(0)
        elif key == Qt.Key.Key_End:
            self.select(len(self._games) - 1)
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            # Tenere premuto Invio non deve avviare il gioco più volte.
            if self._games and not event.isAutoRepeat():
                self.launch_requested.emit(self.current_game())
        else:
            super().keyPressEvent(event)

    def wheelEvent(self, event) -> None:
        # I trackpad mandano tanti piccoli movimenti: si sommano fino a uno scatto.
        delta = event.angleDelta()
        self._wheel += delta.x() if abs(delta.x()) > abs(delta.y()) else delta.y()
        steps = int(self._wheel / 120)
        if steps:
            self._wheel -= steps * 120
            self.select(self._index - steps)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            index = self.index_at(event.position())
            if index is not None:
                self.select(index)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            if self._games and self.index_at(event.position()) == self._index:
                self.launch_requested.emit(self.current_game())

    def contextMenuEvent(self, event) -> None:
        index = self.index_at(QPointF(event.pos()))
        if index is not None:
            self.select(index)
            self.menu_requested.emit(self._games[index], event.globalPos())


def _cover_rect() -> QRect:
    """La copertina con l'origine al centro, attorno a cui ruota."""
    width, height = COVER_SIZE.width(), COVER_SIZE.height()
    return QRect(-width // 2, -height // 2, width, height)


def _image_rect(image: QPixmap) -> QRectF:
    """Come _cover_rect, ma con il riflesso che prosegue sotto."""
    return QRectF(_cover_rect().topLeft(), image.size())


def _font(pixels: int) -> QFont:
    font = QFont()
    font.setPixelSize(pixels)
    return font
