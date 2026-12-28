"""Finestra delle impostazioni."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QWidget

from launcher.i18n import AUTOMATIC, LANGUAGES, tr
from launcher.preferences import Preferences
from launcher.ui.theme import ACCENTS


class SettingsDialog(QDialog):
    def __init__(self, parent: QWidget | None, preferences: Preferences) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Impostazioni"))
        self.setMinimumWidth(360)

        self.language_box = _choice_box(
            {AUTOMATIC: tr("Come il sistema"), **LANGUAGES}, preferences.language
        )
        self.accent_box = _choice_box(
            {
                "white": tr("Bianco"),
                "blue": tr("Blu"),
                "green": tr("Verde"),
                "purple": tr("Viola"),
                "orange": tr("Arancione"),
                "red": tr("Rosso"),
            },
            preferences.accent,
        )
        for index in range(self.accent_box.count()):
            color = ACCENTS[self.accent_box.itemData(index)].color
            self.accent_box.setItemIcon(index, _color_icon(color))
        self.stars_box = _choice_box(
            {"many": tr("Tante"), "few": tr("Poche"), "none": tr("Nessuna")},
            preferences.stars,
        )
        self.intro_box = _choice_box(
            {"full": tr("Completa"), "short": tr("Breve"), "off": tr("Spenta")},
            preferences.intro,
        )

        buttons = QDialogButtonBox()
        buttons.addButton(tr("Salva"), QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton(tr("Annulla"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QFormLayout(self)
        layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        layout.addRow(tr("Lingua"), self.language_box)
        layout.addRow(tr("Colore"), self.accent_box)
        layout.addRow(tr("Stelle"), self.stars_box)
        layout.addRow(tr("Animazione iniziale"), self.intro_box)
        layout.addRow(buttons)

    def preferences(self) -> Preferences:
        return Preferences(
            language=self.language_box.currentData(),
            accent=self.accent_box.currentData(),
            stars=self.stars_box.currentData(),
            intro=self.intro_box.currentData(),
        )


def _choice_box(names: dict[str, str], current: str) -> QComboBox:
    box = QComboBox()
    for value, name in names.items():
        box.addItem(name, value)
    box.setCurrentIndex(box.findData(current))
    return box


def _color_icon(color: str) -> QIcon:
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("#8a8a8a"), 1.5))  # il bianco si vede anche sul chiaro
    painter.setBrush(QColor(color))
    painter.drawEllipse(QRectF(3, 3, 26, 26))
    painter.end()
    return QIcon(pixmap)
