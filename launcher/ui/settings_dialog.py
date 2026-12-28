"""Finestra delle impostazioni."""

from PySide6.QtCore import QPoint, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGridLayout,
    QToolButton,
    QWidget,
)

from launcher.i18n import AUTOMATIC, LANGUAGES, tr
from launcher.preferences import Preferences
from launcher.ui.theme import ACCENTS, THEMES, Theme


PREVIEW = QSize(104, 62)
PREVIEW_STARS = ((14, 40), (27, 13), (45, 30), (62, 50), (74, 18), (92, 37))


class SettingsDialog(QDialog):
    def __init__(self, parent: QWidget | None, preferences: Preferences) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Impostazioni"))
        self.setMinimumWidth(360)

        self.language_box = _choice_box(
            {AUTOMATIC: tr("Come il sistema"), **LANGUAGES}, preferences.language
        )
        self.theme_picker = ThemePicker(
            {
                "night": tr("Nero stellato"),
                "blue": tr("Blu notte"),
                "graphite": tr("Grafite"),
                "teal": tr("Petrolio"),
                "purple": tr("Ametista"),
                "sunset": tr("Tramonto"),
            },
            preferences.theme,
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
        self.sounds_box = _choice_box(
            {"on": tr("Accesi"), "off": tr("Spenti")}, preferences.sounds
        )

        buttons = QDialogButtonBox()
        buttons.addButton(tr("Salva"), QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton(tr("Annulla"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QFormLayout(self)
        layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        layout.addRow(tr("Lingua"), self.language_box)
        layout.addRow(tr("Tema"), self.theme_picker)
        layout.addRow(tr("Colore"), self.accent_box)
        layout.addRow(tr("Stelle"), self.stars_box)
        layout.addRow(tr("Animazione iniziale"), self.intro_box)
        layout.addRow(tr("Suoni"), self.sounds_box)
        layout.addRow(buttons)

    def preferences(self) -> Preferences:
        return Preferences(
            language=self.language_box.currentData(),
            theme=self.theme_picker.chosen(),
            accent=self.accent_box.currentData(),
            stars=self.stars_box.currentData(),
            intro=self.intro_box.currentData(),
            sounds=self.sounds_box.currentData(),
        )


class ThemePicker(QWidget):
    """Un'anteprima da premere per ogni tema."""

    def __init__(self, names: dict[str, str], current: str) -> None:
        super().__init__()
        self._buttons: dict[str, QToolButton] = {}
        group = QButtonGroup(self)  # ne resta scelto sempre uno solo
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        for number, (value, name) in enumerate(names.items()):
            button = QToolButton()
            button.setCheckable(True)
            button.setChecked(value == current)
            button.setText(name)
            button.setIcon(QIcon(_preview(THEMES[value])))
            button.setIconSize(PREVIEW)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            group.addButton(button)
            layout.addWidget(button, *divmod(number, 3))
            self._buttons[value] = button

    def choices(self) -> tuple[str, ...]:
        return tuple(self._buttons)

    def choose(self, value: str) -> None:
        self._buttons[value].setChecked(True)

    def chosen(self) -> str:
        return next(value for value, button in self._buttons.items() if button.isChecked())


def _preview(theme: Theme) -> QPixmap:
    pixmap = QPixmap(PREVIEW * 2)  # il doppio, così è nitida su ogni schermo
    pixmap.setDevicePixelRatio(2)
    area = QRect(QPoint(0, 0), PREVIEW)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.fillRect(area, theme.background(area))
    painter.setPen(QPen(QColor(theme.star), 1.6, c=Qt.PenCapStyle.RoundCap))
    painter.drawPoints([QPoint(x, y) for x, y in PREVIEW_STARS])
    painter.end()
    return pixmap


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
