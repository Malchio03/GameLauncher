"""Finestra delle impostazioni."""

from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QWidget

from launcher.i18n import AUTOMATIC, LANGUAGES, tr


class SettingsDialog(QDialog):
    def __init__(self, parent: QWidget | None, language: str) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Impostazioni"))
        self.setMinimumWidth(360)

        self.language_box = QComboBox()
        self.language_box.addItem(tr("Come il sistema"), AUTOMATIC)
        for code, name in LANGUAGES.items():
            self.language_box.addItem(name, code)
        # Un valore sconosciuto nel file equivale a "come il sistema".
        self.language_box.setCurrentIndex(max(0, self.language_box.findData(language)))

        buttons = QDialogButtonBox()
        buttons.addButton(tr("Salva"), QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton(tr("Annulla"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QFormLayout(self)
        layout.addRow(tr("Lingua"), self.language_box)
        layout.addRow(buttons)

    def language(self) -> str:
        return self.language_box.currentData()
