"""Finestra principale: carosello dei giochi, ricerca e azioni."""

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from launcher.models import Game
from launcher.platforms import LaunchError, launch_game
from launcher.storage import LibraryError, load_games, save_games
from launcher.stores import Installed, find_installed, only_new
from launcher.ui.carousel import Carousel
from launcher.ui.cover_fetcher import CoverFetcher
from launcher.ui.game_dialog import GameDialog
from launcher.ui.import_dialog import ImportDialog
from launcher.ui.intro import Intro
from launcher.ui.stars import lasting_stars

STYLE = """
#content { background: black; }
#content QLabel { color: #9a9a9a; font-size: 13px; }
#content QLabel#heading { color: white; font-size: 22px; }
#content QLineEdit, #content QPushButton {
    background: #1c1c1c; color: white; border: 1px solid #3a3a3a;
    border-radius: 14px; padding: 6px 14px; font-size: 13px;
}
#content QLineEdit:focus, #content QPushButton:focus { border-color: #5b9dff; }
#content QPushButton:hover { background: #2c2c2c; }
"""


class MainWindow(QMainWindow):
    def __init__(
        self,
        library_path: Path,
        cover_fetcher: CoverFetcher,
        launch: Callable[[str], None] = launch_game,
        find_installed: Callable[[], Installed] = find_installed,
    ) -> None:
        super().__init__()
        self._library_path = library_path
        self._launch = launch
        self._find_installed = find_installed
        self._fetcher = cover_fetcher
        self._fetcher.found.connect(self._on_cover_found)
        self._fetcher.failed.connect(self._on_cover_failed)
        self._notes: dict[str, str] = {}
        self._games = load_games(library_path)

        self.setWindowTitle("Game Launcher")
        self.resize(1120, 680)

        heading = QLabel("I miei giochi")
        heading.setObjectName("heading")

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Cerca un gioco…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setMaximumWidth(260)
        self.search_edit.textChanged.connect(self._refresh)

        import_button = QPushButton("Importa giochi")
        import_button.setToolTip("Cerca i giochi installati con Steam ed Epic Games")
        import_button.clicked.connect(self._import_games)

        add_button = QPushButton("Aggiungi gioco")
        add_button.clicked.connect(self._add_game)

        self.carousel = Carousel()
        self.carousel.launch_requested.connect(self._play)
        self.carousel.menu_requested.connect(self._show_menu)
        self.search_edit.returnPressed.connect(self.carousel.setFocus)

        hints = QLabel("← →  Scorri      Invio  Avvia      Tasto destro  Opzioni")
        hints.setContentsMargins(24, 0, 24, 0)
        hints.setAlignment(Qt.AlignmentFlag.AlignRight)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(24, 0, 24, 0)
        top_bar.addWidget(heading)
        top_bar.addStretch()
        top_bar.addWidget(self.search_edit, stretch=1)
        top_bar.addWidget(import_button)
        top_bar.addWidget(add_button)

        content = QWidget()
        content.setObjectName("content")
        content.setStyleSheet(STYLE)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 18, 0, 14)  # il carosello arriva ai bordi
        layout.addLayout(top_bar)
        layout.addWidget(self.carousel, stretch=1)
        layout.addWidget(hints)
        self.setCentralWidget(content)

        QShortcut(QKeySequence.StandardKey.Find, self, self.search_edit.setFocus)
        QShortcut(QKeySequence.StandardKey.FullScreen, self, self._toggle_full_screen)

        self.intro = Intro(self)
        self.intro.finished.connect(self.carousel.setFocus)
        # Alcune stelle dell'intro restano a fluttuare dietro le copertine.
        self.carousel.set_stars(lasting_stars(self.intro.stars()))
        self.intro.finished.connect(self.carousel.float_stars)
        self.intro.hide()

        self._refresh()
        self.carousel.setFocus()
        for game in self._games:
            self._request_cover(game)

    def play_intro(self) -> None:
        self.intro.setGeometry(self.rect())
        self.intro.start()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.intro.setGeometry(self.rect())

    def _toggle_full_screen(self) -> None:
        self.setWindowState(self.windowState() ^ Qt.WindowState.WindowFullScreen)

    def _refresh(self) -> None:
        """Mostra nel carosello i giochi che corrispondono alla ricerca."""
        query = self.search_edit.text().strip().casefold()
        visible = [game for game in self._games if query in game.name.casefold()]
        self.carousel.set_games(
            sorted(visible, key=lambda game: game.name.casefold()),
            empty_message=(
                "Nessun gioco corrisponde alla ricerca."
                if self._games
                else "La libreria è vuota: premi «Importa giochi» o «Aggiungi gioco»."
            ),
        )

    # --- azioni sui giochi -----------------------------------------------

    def _show_menu(self, game: Game, position: QPoint) -> None:
        menu = QMenu(self)
        menu.addAction("Avvia", lambda: self._play(game))
        menu.addAction("Modifica…", lambda: self._edit_game(game))
        menu.addAction("Rimuovi dalla libreria…", lambda: self._remove_game(game))
        menu.exec(position)

    def _play(self, game: Game) -> None:
        try:
            self._launch(game.executable)
        except LaunchError as error:
            QMessageBox.warning(self, f"Impossibile avviare {game.name}", str(error))

    def _add_game(self) -> None:
        dialog = GameDialog(self)
        if dialog.exec():
            game = dialog.game()
            if self._save([*self._games, game]):
                self.search_edit.clear()
                self.carousel.select_game(game.id)
                self._request_cover(game)

    def _import_games(self) -> None:
        """Propone i giochi di Steam ed Epic che non sono ancora in libreria."""
        found = self._find_installed()
        note = ""
        if found.unreadable:
            names = ", ".join(path.name for path in found.unreadable)
            note = f"File non leggibili: {names}"
        new = only_new(found.games, self._games)
        if not new:
            message = (
                "I giochi di Steam ed Epic Games sono già tutti in libreria."
                if found.games
                else "Non ho trovato giochi installati con Steam o Epic Games."
            )
            QMessageBox.information(self, "Importa giochi", f"{message}\n{note}".strip())
            return

        dialog = ImportDialog(self, new, note)
        if dialog.exec():
            chosen = dialog.chosen()
            if self._save([*self._games, *chosen]):
                self.search_edit.clear()
                for game in chosen:
                    self._request_cover(game)

    def _edit_game(self, game: Game) -> None:
        # Nel frattempo può essere arrivata la copertina: si parte dai dati attuali.
        game = self._current_version(game) or game
        dialog = GameDialog(self, game)
        if not dialog.exec():
            return
        edited = dialog.game()
        if (
            edited.name != game.name
            and edited.cover == game.cover
            and self._is_downloaded(game.cover)
        ):
            # Era la copertina del vecchio nome: ne serve un'altra.
            edited = replace(edited, cover=None)
        if self._replace_game(edited):
            self._request_cover(edited)

    def _remove_game(self, game: Game) -> None:
        answer = QMessageBox.question(
            self,
            "Rimuovi gioco",
            f"Rimuovere «{game.name}» dalla libreria?\nI file del gioco non vengono toccati.",
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._save([other for other in self._games if other.id != game.id])

    # --- copertine -------------------------------------------------------

    def _request_cover(self, game: Game) -> None:
        """Cerca la copertina, ma non tocca mai quelle scelte a mano."""
        missing_download = self._is_downloaded(game.cover) and not Path(game.cover).exists()
        if game.cover is None or missing_download:
            self._set_note(game, "Ricerca della copertina…")
            self._fetcher.request(game)
        else:
            self._set_note(game, None)

    def _on_cover_found(self, game: Game, cover: str) -> None:
        if self._current_version(game) == game:
            self._set_note(game, None)
            self._replace_game(replace(game, cover=cover))

    def _on_cover_failed(self, game: Game, reason: str) -> None:
        if self._current_version(game) == game:
            self._set_note(game, reason)

    def _is_downloaded(self, cover: str | None) -> bool:
        return cover is not None and Path(cover).parent == self._fetcher.covers_dir

    def _set_note(self, game: Game, note: str | None) -> None:
        if note:
            self._notes[game.id] = note
        else:
            self._notes.pop(game.id, None)
        self.carousel.set_notes(self._notes)

    # --- dati ------------------------------------------------------------

    def _current_version(self, game: Game) -> Game | None:
        """Lo stesso gioco com'è ora: può essere cambiato o non esserci più."""
        return next((other for other in self._games if other.id == game.id), None)

    def _replace_game(self, game: Game) -> bool:
        return self._save([game if other.id == game.id else other for other in self._games])

    def _save(self, games: list[Game]) -> bool:
        """Aggiorna la finestra solo se il salvataggio è riuscito."""
        try:
            save_games(self._library_path, games)
        except LibraryError as error:
            QMessageBox.critical(self, "Salvataggio non riuscito", str(error))
            return False
        self._games = games
        self._refresh()
        return True
