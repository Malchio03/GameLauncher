"""Un interruttore acceso/spento, disegnato come il resto dell'app."""

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QWidget


class Toggle(QAbstractButton):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(QSize(44, 26))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)  # anche da tastiera

    def paintEvent(self, event) -> None:
        on = self.isChecked()
        border = "white" if on else "#3a3a3a"
        if self.hasFocus():
            border = "#5b9dff"  # come gli altri pulsanti
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(border), 2 if self.hasFocus() else 1))
        painter.setBrush(QColor("white" if on else "#1c1c1c"))
        painter.drawRoundedRect(QRectF(2, 2, 40, 22), 11, 11)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("black" if on else "#9a9a9a"))
        painter.drawEllipse(QRectF(23 if on else 5, 5, 16, 16))
