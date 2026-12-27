import pytest
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMessageBox

from launcher.models import Game
from launcher.platforms import LaunchError
from launcher.storage import LibraryError, load_games, save_games
from launcher.stores import Installed
from launcher.ui import main_window
from launcher.ui.main_window import MainWindow

DOOM = Game(name="Doom", executable="doom.exe", cover="/mie/doom.png")
CELESTE = Game(name="Celeste", executable="celeste.exe", cover="/mie/celeste.png")
ZELDA = Game(name="Zelda", executable="zelda.exe")


class FakeFetcher(QObject):
    """Registra le richieste invece di usare la rete."""

    found = Signal(object, str)
    failed = Signal(object, str)

    def __init__(self, covers_dir):
        super().__init__()
        self.covers_dir = covers_dir
        self.requested = []

    def request(self, game):
        self.requested.append(game)


@pytest.fixture
def library(tmp_path):
    path = tmp_path / "library.json"
    save_games(path, [DOOM, CELESTE])
    return path


@pytest.fixture
def fetcher(tmp_path):
    return FakeFetcher(tmp_path / "covers")


def names(window):
    return [game.name for game in window.carousel.games()]


def fake_dialog(result):
    class FakeDialog:
        def __init__(self, parent, game=None):
            pass

        def exec(self):
            return True

        def game(self):
            return result

    return FakeDialog


def test_games_are_sorted_and_filtered(library, fetcher):
    window = MainWindow(library, fetcher)
    assert names(window) == ["Celeste", "Doom"]

    window.search_edit.setText("DOO")
    assert names(window) == ["Doom"]

    window.search_edit.setText("zelda")
    assert names(window) == []
    assert "Nessun gioco" in window.carousel.accessibleName()


def test_the_chosen_game_is_launched(library, fetcher):
    launched = []
    window = MainWindow(library, fetcher, launch=launched.append)
    window.carousel.select(1)

    window.carousel.launch_requested.emit(window.carousel.current_game())

    assert launched == ["doom.exe"]


def test_launch_error_is_shown(library, fetcher, monkeypatch):
    def fail(executable):
        raise LaunchError("File non trovato")

    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[2]))
    window = MainWindow(library, fetcher, launch=fail)

    window._play(DOOM)

    assert warnings == ["File non trovato"]


def test_added_game_is_saved_selected_and_gets_its_cover(library, fetcher, monkeypatch):
    monkeypatch.setattr(main_window, "GameDialog", fake_dialog(ZELDA))
    window = MainWindow(library, fetcher)
    window.search_edit.setText("doom")

    window._add_game()

    assert load_games(library) == [DOOM, CELESTE, ZELDA]
    assert window.carousel.current_game() == ZELDA
    assert fetcher.requested == [ZELDA]  # non quelli con una copertina scelta a mano

    fetcher.found.emit(ZELDA, "/scaricate/1.jpg")
    assert load_games(library)[2].cover == "/scaricate/1.jpg"


def test_late_cover_is_ignored_if_the_game_was_removed(library, fetcher, monkeypatch):
    save_games(library, [DOOM, ZELDA])
    monkeypatch.setattr(
        QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes
    )
    window = MainWindow(library, fetcher)
    window._remove_game(ZELDA)

    fetcher.found.emit(ZELDA, "/scaricate/1.jpg")

    assert load_games(library) == [DOOM]


def test_renaming_replaces_only_downloaded_covers(library, fetcher, monkeypatch):
    fetcher.covers_dir.mkdir()
    downloaded = fetcher.covers_dir / "1.jpg"
    downloaded.touch()
    automatic = Game(name="Zelda", executable="z.exe", cover=str(downloaded))
    save_games(library, [DOOM, automatic])
    window = MainWindow(library, fetcher)
    assert fetcher.requested == []

    for game, expected in ((automatic, None), (DOOM, DOOM.cover)):
        edited = Game(id=game.id, name="Nuovo", executable="n.exe", cover=game.cover)
        monkeypatch.setattr(main_window, "GameDialog", fake_dialog(edited))
        window._edit_game(game)
        assert window._current_version(game).cover == expected

    assert [game.id for game in fetcher.requested] == [automatic.id]


def test_deleted_download_is_requested_again(library, fetcher):
    lost = Game(name="Zelda", executable="z.exe", cover=str(fetcher.covers_dir / "1.jpg"))
    save_games(library, [lost])
    MainWindow(library, fetcher)
    assert fetcher.requested == [lost]


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (QMessageBox.StandardButton.Yes, [CELESTE]),
        (QMessageBox.StandardButton.No, [DOOM, CELESTE]),
    ],
)
def test_game_is_removed_only_after_confirmation(
    library, fetcher, monkeypatch, answer, expected
):
    monkeypatch.setattr(QMessageBox, "question", lambda *args: answer)
    window = MainWindow(library, fetcher)

    window._remove_game(DOOM)

    assert load_games(library) == expected


def test_failed_save_leaves_the_window_unchanged(library, fetcher, monkeypatch):
    def fail(path, games):
        raise LibraryError("disco pieno")

    errors = []
    monkeypatch.setattr(main_window, "save_games", fail)
    monkeypatch.setattr(QMessageBox, "critical", lambda *args: errors.append(args[2]))
    window = MainWindow(library, fetcher)

    window._save([])

    assert errors == ["disco pieno"]
    assert names(window) == ["Celeste", "Doom"]


def test_some_stars_keep_floating_after_the_intro(library, fetcher):
    window = MainWindow(library, fetcher)
    assert 0 < len(window.carousel._stars) < len(window.intro.stars())
    assert not window.carousel._stars_timer.isActive()

    window.intro.finished.emit()

    assert window.carousel._stars_timer.isActive()


def test_imported_games_are_saved_and_get_their_covers(library, fetcher, monkeypatch):
    portal = Game(name="Portal 2", executable="steam://rungameid/620")
    hades = Game(name="Hades", executable="steam://rungameid/1145360")
    doom = Game(name="DOOM", executable="steam://rungameid/2280")  # già in libreria
    proposed = []

    class FakeDialog:
        def __init__(self, parent, games, note):
            proposed.extend(games)

        def exec(self):
            return True

        def chosen(self):
            return [portal]

    monkeypatch.setattr(main_window, "ImportDialog", FakeDialog)
    window = MainWindow(
        library, fetcher, find_installed=lambda: Installed([portal, hades, doom])
    )

    window._import_games()

    assert proposed == [portal, hades]
    assert load_games(library) == [DOOM, CELESTE, portal]
    assert fetcher.requested == [portal]


@pytest.mark.parametrize(
    ("found", "expected"),
    [([], "Non ho trovato"), ([Game(name="doom", executable="steam://rungameid/1")], "già")],
)
def test_import_explains_when_there_is_nothing_to_add(
    library, fetcher, monkeypatch, tmp_path, found, expected
):
    messages = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: messages.append(args[2]))
    result = Installed(found, [tmp_path / "rotto.acf"])
    window = MainWindow(library, fetcher, find_installed=lambda: result)

    window._import_games()

    assert expected in messages[0] and "rotto.acf" in messages[0]
    assert load_games(library) == [DOOM, CELESTE]
