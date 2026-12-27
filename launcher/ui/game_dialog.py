from dataclasses import replace
from pathlib import Path
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QWidget,
)
from launcher.i18n import tr
from launcher.models import Game

def split_categories(text: str) -> tuple[str, ...]:
    """Da "Horror, da finire, horror" a ("Horror", "da finire")."""
    unique: dict[str, str] = {}
    for part in text.split(","):
        category = part.strip()
        if category:
            unique.setdefault(category.casefold(), category)
    return tuple(unique.values())


class GameDialog(QDialog):
    def __init__(self, parent: QWidget | None = None, game: Game | None = None) -> None:
        super().__init__(parent)
        self._original = game
        self.setWindowTitle(tr("Modifica gioco") if game else tr("Aggiungi gioco"))
        self.setMinimumWidth(480)

        self.name_edit = QLineEdit(game.name if game else "")
        self.executable_edit = QLineEdit(game.executable if game else "")
        self.cover_edit = QLineEdit((game.cover or "") if game else "")
        self.cover_edit.setPlaceholderText(tr("Vuota: la cerca da solo in base al nome"))

        self.categories_edit = QLineEdit(", ".join(game.categories) if game else "")
        self.categories_edit.setPlaceholderText(tr("Separate da virgole: Horror, Da finire"))

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setText(tr("Salva"))
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("Annulla"))
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject) 

        layout = QFormLayout(self) # QFormLayout organizza i campi in righe con etichetta e componenti
        layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        layout.addRow(
            tr("File del gioco"), self._with_browse(self.executable_edit, self._browse_executable)
        )
        layout.addRow(tr("Nome"), self.name_edit)
        layout.addRow(
            tr("Copertina"), self._with_browse(self.cover_edit, self._browse_cover)
        )
        layout.addRow(tr("Categorie"), self.categories_edit)
        layout.addRow(self.buttons)

        self.name_edit.textChanged.connect(self._update_save_button)
        self.executable_edit.textChanged.connect(self._update_save_button)
        self._update_save_button()

    def game(self) -> Game:
        """Il suo compito è recuperare i dati inseriti dall'utente e trasformarli in un oggetto Game."""
        name = self.name_edit.text().strip()
        executable = self.executable_edit.text().strip()
        cover = self.cover_edit.text().strip() or None
        categories = split_categories(self.categories_edit.text())

        # se stiamo modificando un gioco esistente, utilizziamo replace()
        if self._original:
            return replace(
                self._original,
                name=name,
                executable=executable,
                cover=cover,
                categories=categories,
            )
        
        return Game(name=name, executable=executable, cover=cover, categories=categories)
    
    def _with_browse(self, edit: QLineEdit, on_click) -> QWidget:
        button = QPushButton(tr("Sfoglia…"))
        button.setAutoDefault(False)
        button.clicked.connect(on_click)
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(edit)
        layout.addWidget(button)
        return row
    
    def _browse_executable(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("Scegli il gioco"),
            "",
            tr("Giochi (*.exe *.lnk *.bat *.url *.app);;Tutti i file (*)"),
        )
        if path:
            self.executable_edit.setText(path)
            if not self.name_edit.text().strip():
                self.name_edit.setText(Path(path).stem)

    def _browse_cover(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("Scegli la copertina"),
            "",
            tr("Immagini (*.png *.jpg *.jpeg *.webp *.bmp)"),
        )
        if path:
            self.cover_edit.setText(path)

    def _update_save_button(self) -> None:
        complete = bool(
            self.name_edit.text().strip() and self.executable_edit.text().strip()
        )
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(complete)
