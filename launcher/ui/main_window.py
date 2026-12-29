"""Finestra principale: carosello dei giochi, ricerca e azioni."""

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, QSettings, QSize, Qt, QTimer
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from launcher.i18n import set_language, tr
from launcher.models import Game, unique_categories
from launcher.platforms import WINDOWS_APPS, LaunchError, launch_game
from launcher.playtime import Playtime, PlaytimeError, read_playtime
from launcher.preferences import load_preferences, save_preferences
from launcher.storage import LibraryError, load_games, save_games
from launcher.stores import (
    STEAM_DOWNLOADS,
    Installed,
    find_installed,
    only_new,
    steam_app_id,
    store_name,
    uninstall_address,
)
from launcher.tracking import game_location
from launcher.ui.backdrop import Backdrop
from launcher.ui.carousel import Carousel
from launcher.ui.confirm import confirm
from launcher.ui.cover_fetcher import CoverFetcher
from launcher.ui.details_view import DetailsView
from launcher.ui.game_dialog import GameDialog
from launcher.ui.genre_fetcher import GenreFetcher
from launcher.ui.icons import details_icon, download_icon, home_icon, trash_icon
from launcher.ui.import_dialog import ImportDialog
from launcher.ui.intro import DURATION_MS, Intro
from launcher.ui.key_hints import Hint, Key, KeyHints
from launcher.ui.library_view import ALL, LibraryView
from launcher.ui.play_tracker import PlayTracker
from launcher.ui.settings_dialog import SettingsDialog
from launcher.ui.sounds import BACK, LAUNCH, MOVE, OPEN
from launcher.ui.stars import lasting_stars
from launcher.ui.theme import (
    DANGER,
    WINDOWS_STYLE,
    accent,
    set_accent,
    set_theme,
    style_sheet,
)

INTRO_MS = {"full": DURATION_MS, "short": 2500}  # "off" non c'è: niente animazione
STOP_WAIT_MS = 10_000  # quanto si aspetta che un gioco si chiuda da solo
UNINSTALL_CHECK_MS = 3_000
UNINSTALL_CHECKS = 200  # dieci minuti: poi si pensa che l'utente ci abbia ripensato


class MainWindow(QMainWindow):
    def __init__(
        self,
        library_path: Path,
        cover_fetcher: CoverFetcher,
        settings: QSettings,
        launch: Callable[[str], None] = launch_game,
        find_installed: Callable[[], Installed] = find_installed,
        read_playtime: Callable[[str], Playtime | None] = read_playtime,
        genre_fetcher: GenreFetcher | None = None,  # senza, i generi non si cercano
        tracker: PlayTracker | None = None,  # senza, le ore non si misurano
        find_updates: Callable[[], set[int]] = set,  # id di Steam da aggiornare
        play_sound: Callable[[str], None] | None = None,  # senza, non ci sono suoni
        locate: Callable[[str], Path | None] = game_location,
    ) -> None:
        super().__init__()
        self._library_path = library_path
        self._launch = launch
        self._sound = play_sound
        self._locate = locate
        self._find_installed = find_installed
        self._read_playtime = read_playtime
        self._fetcher = cover_fetcher
        self._settings = settings
        self._preferences = load_preferences(settings)
        self._fetcher.found.connect(self._on_cover_found)
        self._fetcher.failed.connect(self._on_cover_failed)
        self._genre_fetcher = genre_fetcher
        if genre_fetcher:
            genre_fetcher.found.connect(self._on_genres_found)
        self._tracker = tracker
        if tracker:
            tracker.updated.connect(self._on_game_followed)
        self._find_updates = find_updates
        self._updates = find_updates()
        self._notes: dict[str, str] = {}
        # I giochi che si stanno disinstallando, con i controlli che restano da fare.
        self._uninstalling: dict[str, int] = {}
        self._missing: set[str] = set()  # non trovati all'ultimo controllo
        self._uninstall_timer = QTimer(self)
        self._uninstall_timer.setInterval(UNINSTALL_CHECK_MS)
        self._uninstall_timer.timeout.connect(self._check_uninstalled)
        self._games = load_games(library_path)
        # La sezione aperta nel carosello, o None se mostra tutti i giochi.
        self._section: str | None = None

        self.setWindowTitle("Game Launcher")
        self.setStyleSheet(WINDOWS_STYLE)
        self.resize(1120, 680)
        self.setMinimumWidth(800)  # le icone e i comandi in basso devono starci tutti

        # I testi vengono scritti da _retranslate(), anche quando cambia la lingua.
        self.heading = QLabel()
        self.heading.setObjectName("heading")

        self.search_edit = QLineEdit()
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setMaximumWidth(260)
        self.search_edit.textChanged.connect(self._refresh)

        self.library_button = QPushButton()
        self.library_button.clicked.connect(self._show_library)

        self.home_button = QPushButton(home_icon(), "")
        self.home_button.setObjectName("home")
        self.home_button.setIconSize(QSize(18, 18))
        self.home_button.clicked.connect(self._show_home)

        self.back_button = QPushButton("←")
        self.back_button.setObjectName("back")
        self.back_button.clicked.connect(self._go_back)

        self.import_button = QPushButton()
        self.import_button.clicked.connect(self._import_games)

        self.add_button = QPushButton()
        self.add_button.clicked.connect(self._add_game)

        self.settings_button = QPushButton()
        self.settings_button.clicked.connect(self._open_settings)

        self.carousel = Carousel()
        self.carousel.launch_requested.connect(self._play)
        self.carousel.menu_requested.connect(self._show_menu)
        self.carousel.moved.connect(lambda: self._play_sound(MOVE))

        self.library = LibraryView()
        self.library.launch_requested.connect(self._play)
        self.library.menu_requested.connect(self._show_menu)
        self.library.section_requested.connect(self._open_section)
        self.library.grid.moved.connect(lambda: self._play_sound(MOVE))

        self.details = DetailsView()
        self.details.launch_requested.connect(self._play)
        self.details.stop_requested.connect(self._stop)
        self.details.favorite_requested.connect(self._toggle_favorite)
        self.details.to_finish_requested.connect(self._toggle_to_finish)
        self.details.update_requested.connect(self._open_downloads)
        self.details.edit_requested.connect(self._edit_game)
        self.details.uninstall_requested.connect(self._uninstall_game)
        # La vista da cui si è aperta la scheda, per poterci tornare.
        self._before_details: QWidget = self.carousel

        # Una vista alla volta: il carosello, le categorie o la scheda di un gioco.
        self.views = QStackedWidget()
        self.views.addWidget(self.carousel)
        self.views.addWidget(self.library)
        self.views.addWidget(self.details)
        self.search_edit.returnPressed.connect(
            lambda: self.views.currentWidget().setFocus()
        )

        # Le azioni più usate, a portata di clic in ogni vista.
        self.details_button = _icon_button(details_icon())
        self.details_button.clicked.connect(self._open_shown_game)
        self.downloads_button = _icon_button(download_icon())
        self.downloads_button.clicked.connect(self._open_downloads)
        self.uninstall_button = _icon_button(trash_icon(DANGER))
        self.uninstall_button.clicked.connect(self._uninstall_shown_game)

        self.hints = KeyHints()

        bottom_bar = QHBoxLayout()
        bottom_bar.setContentsMargins(24, 0, 0, 0)  # a destra il margine è nei comandi
        bottom_bar.addWidget(self.details_button)
        bottom_bar.addWidget(self.downloads_button)
        bottom_bar.addWidget(self.uninstall_button)
        bottom_bar.addWidget(self.hints, stretch=1)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(24, 0, 24, 0)
        top_bar.addWidget(self.home_button)
        top_bar.addWidget(self.back_button)
        top_bar.addWidget(self.heading)
        top_bar.addStretch()
        top_bar.addWidget(self.search_edit, stretch=1)
        top_bar.addWidget(self.library_button)
        top_bar.addWidget(self.import_button)
        top_bar.addWidget(self.add_button)
        top_bar.addWidget(self.settings_button)

        content = Backdrop()
        content.setObjectName("content")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 18, 0, 14)  # il carosello arriva ai bordi
        layout.addLayout(top_bar)
        layout.addWidget(self.views, stretch=1)
        layout.addLayout(bottom_bar)
        self.setCentralWidget(content)

        QShortcut(QKeySequence.StandardKey.Find, self, self.search_edit.setFocus)
        QShortcut(QKeySequence.StandardKey.FullScreen, self, self._toggle_full_screen)

        self.intro = Intro(self)
        self.intro.finished.connect(self._on_intro_finished)
        self.intro.hide()
        self._apply_look()

        self._retranslate()
        self._show_home()
        for game in self._games:
            self._request_cover(game)
            self._request_genres(game)

    def play_intro(self) -> None:
        duration = INTRO_MS.get(self._preferences.intro)
        if duration is None:
            self._on_intro_finished()
            return
        self.intro.setGeometry(self.rect())
        self.intro.start(duration)

    def _on_intro_finished(self) -> None:
        self.carousel.setFocus()
        self.carousel.float_stars()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.intro.setGeometry(self.rect())

    def changeEvent(self, event) -> None:
        """Tornando da Steam, un gioco può essere stato aggiornato."""
        super().changeEvent(event)
        if event.type() == QEvent.Type.ActivationChange and self.isActiveWindow():
            self._check_updates()

    def closeEvent(self, event) -> None:
        if self._tracker:
            self._tracker.save()
        super().closeEvent(event)

    def _toggle_full_screen(self) -> None:
        self.setWindowState(self.windowState() ^ Qt.WindowState.WindowFullScreen)

    def _retranslate(self) -> None:
        """Riscrive tutti i testi fissi nella lingua attuale."""
        self.search_edit.setPlaceholderText(tr("Cerca un gioco…"))
        self.import_button.setText(tr("Importa giochi"))
        self.import_button.setToolTip(
            tr("Cerca i giochi installati con Steam ed Epic Games")
        )
        self.add_button.setText(tr("Aggiungi gioco"))
        self.settings_button.setText(tr("Impostazioni"))
        self.library_button.setText(tr("Categorie"))
        self.home_button.setToolTip(tr("Torna a tutti i giochi"))
        self.details_button.setToolTip(tr("Scheda del gioco"))
        self.details_button.setAccessibleName(tr("Scheda del gioco"))
        self.uninstall_button.setToolTip(tr("Disinstalla il gioco"))
        self.uninstall_button.setAccessibleName(tr("Disinstalla il gioco"))
        if self._in_details():
            self._load_playtime(self.details.game())  # anche il messaggio va tradotto
        self._refresh()

    # --- viste -----------------------------------------------------------

    def _show_home(self) -> None:
        """Il carosello iniziale, con tutti i giochi."""
        self._show_view(self.carousel, section=None)

    def _show_library(self) -> None:
        self._show_view(self.library, section=None)

    def _open_section(self, key: str) -> None:
        """Il carosello con i soli giochi di una sezione."""
        if key == ALL:
            self._show_home()
            return
        self._show_view(self.carousel, section=key)
        self.carousel.select(0)

    def _go_back(self) -> None:
        """Un passo indietro: scheda, sezione, categorie, carosello iniziale."""
        if self._in_details():
            self._show_view(self._before_details, self._section)
        elif self._section:
            self._show_library()
        else:
            self._show_home()

    def _in_details(self) -> bool:
        return self.views.currentWidget() is self.details

    def _open_shown_game(self) -> None:
        if game := self._shown_game():
            self._open_details(game)

    def _open_details(self, game: Game) -> None:
        if not self._in_details():
            self._before_details = self.views.currentWidget()
        self._load_playtime(game)
        self._show_details(game)
        self._show_view(self.details, self._section)

    def _show_details(self, game: Game) -> None:
        self.details.set_game(
            game,
            needs_update=game.id in self._to_update(),
            playing=self._is_playing(game),
        )

    def _load_playtime(self, game: Game) -> None:
        try:
            playtime, message = self._playtime_of(game)
        except PlaytimeError as error:
            playtime, message = None, str(error)
        self.details.set_playtime(playtime, message)

    def _playtime_of(self, game: Game) -> tuple[Playtime | None, str]:
        """Le ore, e che cosa scrivere se non ci sono."""
        if store_name(game.executable) == "Steam":
            message = tr("Steam non le ha ancora salvate")
            return self._read_playtime(game.executable), message
        if self._tracker is None or not (
            self._tracker.can_measure(game) or self._tracker.store.read(game.id)
        ):
            return None, tr("Non si possono misurare per questo file")
        if self._tracker.error:
            raise PlaytimeError(self._tracker.error)
        message = tr("Si contano quando lo avvii da qui")
        return self._tracker.store.read(game.id), message

    def _on_game_followed(self, game_id: str) -> None:
        game = self.details.game()
        if self._in_details() and game and game.id == game_id:
            self._load_playtime(game)
            self._show_details(game)

    def _shown_game(self) -> Game | None:
        """Il gioco scelto nella vista attuale."""
        if self.views.currentWidget() is self.library:
            cell = self.library.grid.current_cell()
            return cell.game if cell else None
        return self.carousel.current_game()

    def _show_view(self, view: QWidget, section: str | None) -> None:
        before = self._depth()
        self._section = section
        self.views.setCurrentWidget(view)
        self._refresh()
        view.setFocus()
        if self._depth() != before:
            self._play_sound(OPEN if self._depth() > before else BACK)

    def _depth(self) -> int:
        """Quanto si è lontani dal carosello iniziale: dice se si entra o si esce."""
        if self._in_details():
            return 3
        if self._section:
            return 2
        return 1 if self.views.currentWidget() is self.library else 0

    def _play_sound(self, name: str) -> None:
        if self._sound and self._preferences.sounds == "on":
            self._sound(name)

    def _update_navigation(self) -> None:
        """Titolo, pulsanti e suggerimenti adatti a ciò che si sta guardando."""
        in_library = self.views.currentWidget() is self.library
        in_details = self._in_details()
        at_home = not in_library and not in_details and not self._section
        self.home_button.setVisible(in_details or self._section is not None)
        self.back_button.setVisible(not at_home)
        self.library_button.setVisible(at_home)
        self.details_button.setVisible(not in_details)
        self.uninstall_button.setVisible(bool(self._games) and not in_details)
        self._update_downloads_button()
        for widget in (self.search_edit, self.import_button, self.add_button):
            widget.setVisible(not in_details)
        if in_details:
            self.heading.setText(tr("Scheda del gioco"))
            self.back_button.setToolTip(tr("Torna indietro"))
            self.hints.set_hints(
                [
                    Hint((Key.LEFT, Key.RIGHT), tr("Scorri")),
                    Hint((Key.ENTER,), tr("Scegli")),
                    Hint((Key.ESCAPE,), tr("Torna indietro")),
                ]
            )
            return

        self.heading.setText(
            self.library.title_of(self._section) if self._section else tr("I miei giochi")
        )
        back = tr("Torna al carosello") if in_library else tr("Torna alle categorie")
        self.back_button.setToolTip(back)

        arrows = (Key.LEFT, Key.RIGHT)
        if in_library:
            arrows = (Key.LEFT, Key.UP, Key.DOWN, Key.RIGHT)
        hints = [
            Hint(arrows, tr("Scorri")),
            Hint((Key.ENTER,), tr("Avvia")),
            Hint((Key.DETAILS,), tr("Scheda")),
            Hint((Key.RIGHT_CLICK,), tr("Opzioni")),
        ]
        if not at_home:
            hints.append(Hint((Key.ESCAPE,), back))
        self.hints.set_hints(hints)

    def keyPressEvent(self, event) -> None:
        """Riceve i tasti che le viste non usano."""
        if event.key() == Qt.Key.Key_Escape:
            self._go_back()
        elif event.key() == Qt.Key.Key_I and not self._in_details():
            self._open_shown_game()
        else:
            super().keyPressEvent(event)

    def _open_settings(self) -> None:
        old = self._preferences
        dialog = SettingsDialog(self, old)
        if not dialog.exec() or dialog.preferences() == old:
            return
        new = self._preferences = dialog.preferences()
        saved = save_preferences(self._settings, new)
        self._apply_look()
        if new.language != old.language:
            set_language(new.language)
            self._retranslate()
            # I messaggi sulle copertine sono già scritti: si rifà la ricerca.
            for game in [game for game in self._games if game.id in self._notes]:
                self._request_cover(game)
        if not saved:
            QMessageBox.warning(
                self,
                tr("Salvataggio non riuscito"),
                tr(
                    "Impossibile salvare le impostazioni in {path}",
                    path=self._settings.fileName(),
                ),
            )

    def _apply_look(self) -> None:
        """Tema, colore e stelle, subito e senza riavviare."""
        set_theme(self._preferences.theme)
        set_accent(self._preferences.accent)
        self.centralWidget().setStyleSheet(style_sheet())
        # Alcune stelle dell'intro restano a fluttuare dietro le copertine.
        self.carousel.set_stars(lasting_stars(self.intro.stars(), self._preferences.stars))
        self.carousel.redraw()
        self._update_downloads_button()  # il punto ha il colore scelto
        self.centralWidget().update()

    def _refresh(self) -> None:
        """Aggiorna le due viste con i giochi che corrispondono alla ricerca."""
        query = self.search_edit.text().strip().casefold()
        to_update = self._to_update()
        self.library.set_games(self._games, query, to_update)
        self.carousel.set_to_update(to_update)
        if self._section and not self.library.games_in(self._section):
            # L'ultimo gioco della sezione è stato tolto: non c'è più niente da scorrere.
            self._section = None
            if self._in_details():
                self._before_details = self.library  # la scheda resta aperta
            else:
                self.views.setCurrentWidget(self.library)
        if self._in_details() and (game := self._current_version(self.details.game())):
            self._show_details(game)
        self._update_navigation()

        games = self.library.games_in(self._section or ALL)
        visible = [game for game in games if query in game.name.casefold()]
        self.carousel.set_games(
            visible,
            empty_message=(
                tr("Nessun gioco corrisponde alla ricerca.")
                if self._games
                else tr("La libreria è vuota: premi «Importa giochi» o «Aggiungi gioco».")
            ),
        )

    def _show_all(self) -> None:
        """Toglie ricerca e categoria: potrebbero nascondere un gioco appena aggiunto."""
        self.search_edit.clear()
        self.library.show_all()
        if self._section:
            self._show_home()

    # --- azioni sui giochi -----------------------------------------------

    def _show_menu(self, game: Game, position: QPoint) -> None:
        menu = QMenu(self)
        menu.addAction(tr("Avvia"), lambda: self._play(game))
        if self._is_playing(game):
            menu.addAction(tr("Ferma il gioco"), lambda: self._stop(game))
        menu.addAction(tr("Scheda del gioco"), lambda: self._open_details(game))
        menu.addAction(
            tr("Togli dai preferiti") if game.favorite else tr("Aggiungi ai preferiti"),
            lambda: self._toggle_favorite(game),
        )
        menu.addAction(
            tr("Togli da «Da finire»") if game.to_finish else tr("Segna come da finire"),
            lambda: self._toggle_to_finish(game),
        )
        if game.id in self._to_update():
            menu.addAction(tr("Apri i download di Steam"), self._open_downloads)
        menu.addAction(tr("Modifica…"), lambda: self._edit_game(game))
        menu.addAction(tr("Disinstalla…"), lambda: self._uninstall_game(game))
        menu.addAction(tr("Rimuovi dalla libreria…"), lambda: self._remove_game(game))
        menu.exec(position)

    def _play(self, game: Game) -> None:
        session = self._tracker.prepare(game) if self._tracker else None
        try:
            self._launch(game.executable)
        except LaunchError as error:
            QMessageBox.warning(self, tr("Impossibile avviare {name}", name=game.name), str(error))
            return
        self._play_sound(LAUNCH)
        if session:
            self._tracker.start(session)

    def _is_playing(self, game: Game) -> bool:
        return self._tracker is not None and self._tracker.is_playing(game)

    def _stop(self, game: Game) -> None:
        question = tr(
            "Fermare {name}?\nI progressi non salvati potrebbero andare persi.", name=game.name
        )
        confirmed = confirm(self, tr("Ferma il gioco"), question, tr("Ferma"))
        if confirmed and self._try_to_stop(game):
            QTimer.singleShot(STOP_WAIT_MS, self, lambda: self._stop_if_still_open(game))

    def _stop_if_still_open(self, game: Game) -> None:
        """Alcuni giochi ignorano la richiesta: si forzano solo se lo vuole l'utente."""
        try:
            programs = self._tracker.programs_of(game)
        except OSError:
            return
        if not programs:
            return
        question = tr(
            "{name} è ancora aperto. Chiuderlo lo stesso?\n"
            "I progressi non salvati andranno persi.\n\nProgrammi: {programs}",
            name=game.name,
            programs=", ".join(sorted({path.name for path in programs.values()})),
        )
        if confirm(self, tr("Ferma il gioco"), question, tr("Forza la chiusura")):
            self._try_to_stop(game, force=True)

    def _try_to_stop(self, game: Game, force: bool = False) -> bool:
        try:
            self._tracker.stop(game, force)
        except OSError as error:
            QMessageBox.warning(self, tr("Impossibile fermare {name}", name=game.name), str(error))
            return False
        return True

    def _toggle_favorite(self, game: Game) -> None:
        current = self._current_version(game)
        if current:
            self._replace_game(replace(current, favorite=not current.favorite))

    def _toggle_to_finish(self, game: Game) -> None:
        current = self._current_version(game)
        if current:
            self._replace_game(replace(current, to_finish=not current.to_finish))

    def _add_game(self) -> None:
        dialog = GameDialog(self)
        if dialog.exec():
            game = dialog.game()
            if self._save([*self._games, game]):
                self._show_all()
                self.carousel.select_game(game.id)
                self.library.select_game(game.id)
                self._request_cover(game)
                self._request_genres(game)

    def _import_games(self) -> None:
        """Propone i giochi di Steam ed Epic che non sono ancora in libreria."""
        found = self._find_installed()
        note = ""
        if found.unreadable:
            names = ", ".join(path.name for path in found.unreadable)
            note = tr("File non leggibili: {names}", names=names)
        new = only_new(found.games, self._games)
        if not new:
            message = (
                tr("I giochi di Steam ed Epic Games sono già tutti in libreria.")
                if found.games
                else tr("Non ho trovato giochi installati con Steam o Epic Games.")
            )
            QMessageBox.information(self, tr("Importa giochi"), f"{message}\n{note}".strip())
            return

        dialog = ImportDialog(self, new, note)
        if dialog.exec():
            chosen = dialog.chosen()
            if self._save([*self._games, *chosen]):
                self._show_all()
                for game in chosen:
                    self._request_cover(game)
                    self._request_genres(game)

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
        if (edited.name, edited.executable) != (game.name, game.executable):
            edited = replace(edited, genres_added=False, types_added=False)  # può essere un altro gioco
        if self._replace_game(edited):
            self._request_cover(edited)
            self._request_genres(edited)
            if self._in_details() and edited.executable != game.executable:
                self._load_playtime(edited)
                self._show_details(edited)

    def _remove_game(self, game: Game) -> None:
        question = tr(
            "Rimuovere «{name}» dalla libreria?\nI file del gioco non vengono toccati.",
            name=game.name,
        )
        if confirm(self, tr("Rimuovi gioco"), question, tr("Rimuovi")):
            self._save([other for other in self._games if other.id != game.id])

    # --- disinstallazione ------------------------------------------------

    def _uninstall_shown_game(self) -> None:
        if game := self._shown_game():
            self._uninstall_game(game)

    def _uninstall_game(self, game: Game) -> None:
        """Lo chiede al negozio o a Windows: il launcher non cancella mai i file."""
        if self._is_playing(game):
            message = tr("Prima chiudi il gioco, poi potrai disinstallarlo.")
            QMessageBox.information(self, tr("Disinstalla il gioco"), message)
            return
        store = store_name(game.executable)
        installed = self._locate(game.executable) is not None
        if not installed and (store or not Path(game.executable).exists()):
            self._offer_removal(game)
            return
        if store == "Steam":
            what_happens = tr("Steam ti chiederà conferma, poi cancellerà i file del gioco.")
        elif store:
            what_happens = tr(
                "Si aprirà la libreria di Epic Games: lì premi i tre puntini del gioco"
                " e scegli «Disinstalla»."
            )
        else:
            what_happens = tr(
                "Si aprirà l'elenco delle app di Windows: cerca il gioco e scegli «Disinstalla».\n"
                "Se non c'è, non ha un programma di disinstallazione e i suoi file"
                " vanno eliminati a mano."
            )
        question = tr("Sei sicuro di voler disinstallare «{name}»?", name=game.name)
        message = f"{question}\n{what_happens}"
        if not confirm(self, tr("Disinstalla il gioco"), message, tr("Disinstalla")):
            return
        try:
            self._launch(uninstall_address(game.executable) or WINDOWS_APPS)
        except LaunchError as error:
            title = tr("Impossibile disinstallare {name}", name=game.name)
            QMessageBox.warning(self, title, str(error))
            return
        if installed:  # altrimenti non si potrebbe sapere quando sparisce
            self._uninstalling[game.id] = UNINSTALL_CHECKS
            self._uninstall_timer.start()

    def _check_uninstalled(self) -> None:
        """Quando il gioco non c'è più, propone di toglierlo anche dalla libreria."""
        if not self.isActiveWindow():
            return  # si è ancora in Steam o in Epic: la domanda aspetta il ritorno
        gone = []
        for game_id in list(self._uninstalling):
            game = next((game for game in self._games if game.id == game_id), None)
            self._uninstalling[game_id] -= 1
            if game and self._locate(game.executable) is None:
                # Due volte di seguito: la prima il negozio poteva star scrivendo il file.
                if game_id in self._missing:
                    gone.append(game)
                self._missing.add(game_id)
            else:
                self._missing.discard(game_id)
            if game is None or game in gone or not self._uninstalling[game_id]:
                del self._uninstalling[game_id]
                self._missing.discard(game_id)
        if not self._uninstalling:
            self._uninstall_timer.stop()
        for game in gone:
            self._offer_removal(game)

    def _offer_removal(self, game: Game) -> None:
        question = tr(
            "«{name}» non risulta installato.\nVuoi toglierlo anche dalla libreria?",
            name=game.name,
        )
        # Qui "Annulla" farebbe pensare di annullare la disinstallazione, già avvenuta.
        keep = tr("Tieni in libreria")
        if not confirm(self, tr("Rimuovi gioco"), question, tr("Rimuovi"), keep):
            return
        if self._save([other for other in self._games if other.id != game.id]):
            if self._in_details() and self.details.game().id == game.id:
                self._go_back()

    # --- aggiornamenti ---------------------------------------------------

    def _check_updates(self) -> None:
        updates = self._find_updates()
        if updates != self._updates:
            self._updates = updates
            self._refresh()

    def _to_update(self) -> set[str]:
        """Gli id dei giochi in libreria che Steam deve aggiornare."""
        if not self._updates:
            return set()
        return {game.id for game in self._games if steam_app_id(game.executable) in self._updates}

    def _update_downloads_button(self) -> None:
        """Serve solo a chi ha giochi Steam; un punto avvisa se ce n'è da aggiornare."""
        count = len(self._to_update())
        text = tr("Apri i download di Steam")
        if count:
            text = tr("Apri i download di Steam: giochi da aggiornare {count}", count=count)
        self.downloads_button.setIcon(download_icon(accent().focus if count else None))
        self.downloads_button.setToolTip(text)
        self.downloads_button.setAccessibleName(text)
        self.downloads_button.setVisible(
            any(store_name(game.executable) == "Steam" for game in self._games)
        )

    def _open_downloads(self) -> None:
        try:
            self._launch(STEAM_DOWNLOADS)
        except LaunchError as error:
            QMessageBox.warning(self, tr("Impossibile aprire Steam"), str(error))

    # --- copertine -------------------------------------------------------

    def _request_cover(self, game: Game) -> None:
        """Cerca la copertina, ma non tocca mai quelle scelte a mano."""
        missing_download = self._is_downloaded(game.cover) and not Path(game.cover).exists()
        if game.cover is None or missing_download:
            self._set_note(game, tr("Ricerca della copertina…"))
            self._fetcher.request(game)
        else:
            self._set_note(game, None)

    def _on_cover_found(self, game: Game, cover: str) -> None:
        current = self._same_request(game)
        if current:
            self._set_note(current, None)
            self._replace_game(replace(current, cover=cover))

    def _on_cover_failed(self, game: Game, reason: str) -> None:
        if self._same_request(game):
            self._set_note(game, reason)

    def _same_request(self, game: Game) -> Game | None:
        """Il gioco com'è ora, se la copertina chiesta allora gli serve ancora.

        Preferiti e categorie possono essere cambiati nell'attesa: non contano.
        """
        current = self._current_version(game)
        if current is None:
            return None
        asked = (game.name, game.executable, game.cover)
        return current if (current.name, current.executable, current.cover) == asked else None

    def _is_downloaded(self, cover: str | None) -> bool:
        return cover is not None and Path(cover).parent == self._fetcher.covers_dir

    def _set_note(self, game: Game, note: str | None) -> None:
        if note:
            self._notes[game.id] = note
        else:
            self._notes.pop(game.id, None)
        self.carousel.set_notes(self._notes)

    # --- generi ----------------------------------------------------------

    def _request_genres(self, game: Game) -> None:
        if self._genre_fetcher and not (game.genres_added and game.types_added):
            self._genre_fetcher.request(game)

    def _on_genres_found(self, game: Game, genres: tuple[str, ...]) -> None:
        """Aggiunge i generi alle categorie, senza togliere quelle scritte a mano."""
        current = self._current_version(game)
        if current is None or (current.genres_added and current.types_added):
            return
        if (current.name, current.executable) != (game.name, game.executable):
            return  # nel frattempo è diventato un altro gioco
        categories = unique_categories([*current.categories, *genres])
        self._replace_game(
            replace(current, categories=categories, genres_added=True, types_added=True)
        )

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
            QMessageBox.critical(self, tr("Salvataggio non riuscito"), str(error))
            return False
        self._games = games
        self._refresh()
        return True


def _icon_button(icon: QIcon) -> QPushButton:
    button = QPushButton(icon, "")
    button.setObjectName("icon")
    button.setIconSize(QSize(18, 18))
    button.setFixedSize(34, 34)
    # Il clic non deve togliere le frecce al carosello: qui si arriva solo con Tab.
    button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
    return button
