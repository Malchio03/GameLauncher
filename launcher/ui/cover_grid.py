"""Griglia di copertine divisa in sezioni con un titolo."""

from dataclasses import dataclass

from PySide6.QtCore import QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from launcher.models import Game
from launcher.ui.covers import cover_pixmap
from launcher.ui.theme import accent, white

TILE = QSize(150, 225)  # la copertina
NAME_HEIGHT = 30
GAP = 22
MARGIN = 28
TITLE_HEIGHT = 44


@dataclass(frozen=True)
class Section:
    key: str
    title: str
    games: list[Game]


@dataclass(frozen=True)
class Heading:
    """Il titolo di una sezione: si preme per aprirla nel carosello."""

    section: Section
    rect: QRect

    @property
    def text(self) -> str:
        return f"{self.section.title.upper()}  →"


@dataclass(frozen=True)
class Cell:
    """Una copertina sullo schermo. Lo stesso gioco può stare in più sezioni."""

    game: Game
    section: str
    rect: QRect


class CoverGrid(QWidget):
    launch_requested = Signal(object)  # gioco
    menu_requested = Signal(object, QPoint)  # gioco, posizione sullo schermo
    section_requested = Signal(str)  # chiave della sezione
    current_moved = Signal(QRect)  # la copertina scelta, da rendere visibile
    moved = Signal()  # è stato scelto un altro gioco

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)  # per illuminare il titolo sotto il mouse
        self.setMinimumWidth(TILE.width() + 2 * MARGIN)
        self._sections: list[Section] = []
        self._empty_message = ""
        self._cells: list[Cell] = []
        self._headings: list[Heading] = []
        self._hovered: Heading | None = None
        self._index = 0
        # Copertine già rimpicciolite: quelle originali occupano molta memoria.
        self._cache: dict[tuple[str, str | None], QPixmap] = {}

    # --- contenuto -------------------------------------------------------

    def set_sections(self, sections: list[Section], empty_message: str = "") -> None:
        """Sostituisce le sezioni mantenendo, se possibile, la copertina scelta."""
        current = self.current_cell()
        self._sections = [section for section in sections if section.games]
        self._empty_message = empty_message
        shown = {_cover_key(game) for section in self._sections for game in section.games}
        self._cache = {key: image for key, image in self._cache.items() if key in shown}
        self._arrange()
        self._index = 0
        if current:
            same = [i for i, cell in enumerate(self._cells) if cell.game.id == current.game.id]
            in_section = [i for i in same if self._cells[i].section == current.section]
            self._index = next(iter(in_section + same), 0)
        self._announce()

    def sections(self) -> list[Section]:
        return list(self._sections)

    def current_cell(self) -> Cell | None:
        return self._cells[self._index] if self._cells else None

    def select(self, index: int) -> None:
        if not self._cells:
            return
        before = self._index
        self._index = max(0, min(index, len(self._cells) - 1))
        self._announce()
        self.current_moved.emit(self._cells[self._index].rect)
        if self._index != before:
            self.moved.emit()

    def select_game(self, game_id: str) -> None:
        for index, cell in enumerate(self._cells):
            if cell.game.id == game_id:
                self.select(index)
                return

    def _announce(self) -> None:
        cell = self.current_cell()
        self.setAccessibleName(cell.game.name if cell else self._empty_message)
        self.update()

    # --- geometria -------------------------------------------------------

    def _arrange(self) -> None:
        """Calcola dove va ogni titolo e ogni copertina, dall'alto in basso."""
        step_x, step_y = TILE.width() + GAP, TILE.height() + NAME_HEIGHT + GAP
        columns = max(1, (self.width() - 2 * MARGIN + GAP) // step_x)
        self._cells, self._headings, self._hovered = [], [], None
        metrics = QFontMetrics(_font(13, bold=True))
        y = 0
        for section in self._sections:
            heading = Heading(section, QRect(MARGIN, y, 0, TITLE_HEIGHT))
            heading.rect.setWidth(metrics.horizontalAdvance(heading.text) + 8)
            self._headings.append(heading)
            y += TITLE_HEIGHT
            for number, game in enumerate(section.games):
                row, column = divmod(number, columns)
                corner = QPoint(MARGIN + column * step_x, y + row * step_y)
                self._cells.append(Cell(game, section.key, QRect(corner, TILE)))
            rows = (len(section.games) + columns - 1) // columns  # arrotonda per eccesso
            y += rows * step_y
        self.setMinimumHeight(y)

    def resizeEvent(self, event) -> None:
        self._arrange()

    def index_at(self, point: QPoint) -> int | None:
        return next(
            (i for i, cell in enumerate(self._cells) if cell.rect.contains(point)), None
        )

    def heading_at(self, point: QPoint) -> Heading | None:
        return next((h for h in self._headings if h.rect.contains(point)), None)

    def _index_in_row(self, direction: int) -> int:
        """La copertina più vicina nella riga sopra (-1) o sotto (1)."""
        here = self._cells[self._index].rect
        rows = {cell.rect.y() for cell in self._cells}
        beyond = [y for y in rows if (y - here.y()) * direction > 0]
        if not beyond:
            return self._index
        target = min(beyond, key=lambda y: abs(y - here.y()))
        candidates = [i for i, cell in enumerate(self._cells) if cell.rect.y() == target]
        return min(candidates, key=lambda i: abs(self._cells[i].rect.x() - here.x()))

    # --- disegno ---------------------------------------------------------

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self._cells:
            painter.setPen(white(154))
            painter.setFont(_font(15))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self._empty_message)
            return

        painter.setFont(_font(13, bold=True))
        for heading in self._headings:
            painter.setPen(QColor(accent().color) if heading is self._hovered else white(154))
            painter.drawText(heading.rect, Qt.AlignmentFlag.AlignVCenter, heading.text)

        painter.setFont(_font(13))
        for index, cell in enumerate(self._cells):
            # Si disegna solo ciò che si vede: conta molto con tanti giochi.
            if cell.rect.adjusted(-4, -4, 4, NAME_HEIGHT).intersects(event.rect()):
                self._paint_cell(painter, cell, index == self._index)

    def _paint_cell(self, painter: QPainter, cell: Cell, current: bool) -> None:
        painter.drawPixmap(cell.rect.topLeft(), self._pixmap(cell.game))
        if current:
            color = QColor(accent().color) if self.hasFocus() else white(90)
            painter.setPen(QPen(color, 2))
            painter.drawRect(cell.rect.adjusted(-3, -3, 3, 3))
        painter.setPen(QColor("white") if current else white(200))
        area = QRect(cell.rect.x(), cell.rect.bottom() + 6, TILE.width(), NAME_HEIGHT - 6)
        name = painter.fontMetrics().elidedText(
            cell.game.name, Qt.TextElideMode.ElideRight, area.width()
        )
        painter.drawText(area, Qt.AlignmentFlag.AlignVCenter, name)

    def _pixmap(self, game: Game) -> QPixmap:
        key = _cover_key(game)
        if key not in self._cache:
            ratio = self.devicePixelRatioF()
            image = cover_pixmap(game).scaled(
                TILE * ratio,
                Qt.AspectRatioMode.IgnoreAspectRatio,  # le proporzioni sono già 2:3
                Qt.TransformationMode.SmoothTransformation,
            )
            image.setDevicePixelRatio(ratio)
            self._cache[key] = image
        return self._cache[key]

    # --- comandi ---------------------------------------------------------

    def keyPressEvent(self, event) -> None:
        key = event.key()
        if not self._cells:
            super().keyPressEvent(event)
        elif key == Qt.Key.Key_Left:
            self.select(self._index - 1)
        elif key == Qt.Key.Key_Right:
            self.select(self._index + 1)
        elif key == Qt.Key.Key_Up:
            self.select(self._index_in_row(-1))
        elif key == Qt.Key.Key_Down:
            self.select(self._index_in_row(1))
        elif key == Qt.Key.Key_Home:
            self.select(0)
        elif key == Qt.Key.Key_End:
            self.select(len(self._cells) - 1)
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            # Tenere premuto Invio non deve avviare il gioco più volte.
            if not event.isAutoRepeat():
                self.launch_requested.emit(self._cells[self._index].game)
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        point = event.position().toPoint()
        heading, index = self.heading_at(point), self.index_at(point)
        if heading:
            self.section_requested.emit(heading.section.key)
        elif index is not None:
            self.select(index)

    def mouseMoveEvent(self, event) -> None:
        self._hover(self.heading_at(event.position().toPoint()))

    def leaveEvent(self, event) -> None:
        self._hover(None)

    def _hover(self, heading: Heading | None) -> None:
        if heading is not self._hovered:
            self._hovered = heading
            hand, arrow = Qt.CursorShape.PointingHandCursor, Qt.CursorShape.ArrowCursor
            self.setCursor(hand if heading else arrow)
            self.update()

    def mouseDoubleClickEvent(self, event) -> None:
        index = self.index_at(event.position().toPoint())
        if event.button() == Qt.MouseButton.LeftButton and index is not None:
            self.launch_requested.emit(self._cells[index].game)

    def contextMenuEvent(self, event) -> None:
        index = self.index_at(event.pos())
        if index is not None:
            self.select(index)
            self.menu_requested.emit(self._cells[index].game, event.globalPos())


def _cover_key(game: Game) -> tuple[str, str | None]:
    """Da cosa dipende l'immagine: senza copertina si disegna il nome."""
    return (game.name, game.cover)


def _font(pixels: int, bold: bool = False) -> QFont:
    font = QFont()
    font.setPixelSize(pixels)
    font.setBold(bold)
    return font
