"""Lo sfondo del tema, dietro a tutte le schermate."""

from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QWidget

from launcher.ui.theme import theme


class Backdrop(QWidget):
    def paintEvent(self, event) -> None:
        QPainter(self).fillRect(event.rect(), theme().background(self.rect()))
