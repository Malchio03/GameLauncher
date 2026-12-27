"""Finestra per scegliere quali giochi trovati aggiungere alla libreria."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from launcher.models import Game
from launcher.stores import STEAM_URL


class ImportDialog(QDialog):
    def __init__(self, parent: QWidget | None, games: list[Game], note: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle("Importa giochi")
        self.resize(460, 420)

        self.list = QListWidget()
        for game in sorted(games, key=lambda game: game.name.casefold()):
            store = "Steam" if game.executable.startswith(STEAM_URL) else "Epic Games"
            item = QListWidgetItem(f"{game.name}  ·  {store}", self.list)
            item.setData(Qt.ItemDataRole.UserRole, game)
            item.setCheckState(Qt.CheckState.Checked)
        self.list.itemChanged.connect(self._update_import_button)

        buttons = QDialogButtonBox()
        self.import_button = buttons.addButton(
            "Importa", QDialogButtonBox.ButtonRole.AcceptRole
        )
        buttons.addButton("Annulla", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Togli la spunta ai giochi che non vuoi in libreria."))
        layout.addWidget(self.list)
        if note:
            layout.addWidget(QLabel(note))
        layout.addWidget(buttons)
        self._update_import_button()

    def chosen(self) -> list[Game]:
        items = (self.list.item(row) for row in range(self.list.count()))
        return [
            item.data(Qt.ItemDataRole.UserRole)
            for item in items
            if item.checkState() == Qt.CheckState.Checked
        ]

    def _update_import_button(self) -> None:
        count = len(self.chosen())
        self.import_button.setText(f"Importa ({count})")
        self.import_button.setEnabled(count > 0)
