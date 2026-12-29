from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QObject, QSettings, Qt, Signal
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from launcher.i18n import set_language
from launcher.models import Game
from launcher.platforms import LaunchError
from launcher.playtime import Playtime, PlaytimeError, PlaytimeStore
from launcher.preferences import Preferences
from launcher.storage import LibraryError, load_games, save_games
from launcher.stores import STEAM_DOWNLOADS, Installed
from launcher.ui import main_window
from launcher.ui.key_hints import MARGIN, Key
from launcher.ui.main_window import MainWindow
from launcher.ui.play_tracker import PlayTracker
from launcher.ui.theme import ACCENTS, accent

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


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


class FakeGenres(QObject):
    found = Signal(object, object)

    def __init__(self):
        super().__init__()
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


@pytest.fixture
def settings(tmp_path):
    return QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)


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


def test_games_are_sorted_and_filtered(library, fetcher, settings):
    window = MainWindow(library, fetcher, settings)
    assert names(window) == ["Celeste", "Doom"]

    window.search_edit.setText("DOO")
    assert names(window) == ["Doom"]

    window.search_edit.setText("zelda")
    assert names(window) == []
    assert "Nessun gioco" in window.carousel.accessibleName()


def test_the_chosen_game_is_launched(library, fetcher, settings):
    launched = []
    window = MainWindow(library, fetcher, settings, launch=launched.append)
    window.carousel.select(1)

    window.carousel.launch_requested.emit(window.carousel.current_game())

    assert launched == ["doom.exe"]


def test_launch_error_is_shown(library, fetcher, settings, monkeypatch):
    def fail(executable):
        raise LaunchError("File non trovato")

    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[2]))
    window = MainWindow(library, fetcher, settings, launch=fail)

    window._play(DOOM)

    assert warnings == ["File non trovato"]


def test_added_game_is_saved_selected_and_gets_its_cover(library, fetcher, settings, monkeypatch):
    monkeypatch.setattr(main_window, "GameDialog", fake_dialog(ZELDA))
    window = MainWindow(library, fetcher, settings)
    window.search_edit.setText("doom")

    window._add_game()

    assert load_games(library) == [DOOM, CELESTE, ZELDA]
    assert window.carousel.current_game() == ZELDA
    assert fetcher.requested == [ZELDA]  # non quelli con una copertina scelta a mano

    fetcher.found.emit(ZELDA, "/scaricate/1.jpg")
    assert load_games(library)[2].cover == "/scaricate/1.jpg"


def test_late_cover_is_ignored_if_the_game_was_removed(library, fetcher, settings, monkeypatch):
    save_games(library, [DOOM, ZELDA])
    monkeypatch.setattr(main_window, "confirm", lambda *args: True)
    window = MainWindow(library, fetcher, settings)
    window._remove_game(ZELDA)

    fetcher.found.emit(ZELDA, "/scaricate/1.jpg")

    assert load_games(library) == [DOOM]


def test_renaming_replaces_only_downloaded_covers(library, fetcher, settings, monkeypatch):
    fetcher.covers_dir.mkdir()
    downloaded = fetcher.covers_dir / "1.jpg"
    downloaded.touch()
    automatic = Game(name="Zelda", executable="z.exe", cover=str(downloaded))
    save_games(library, [DOOM, automatic])
    window = MainWindow(library, fetcher, settings)
    assert fetcher.requested == []

    for game, expected in ((automatic, None), (DOOM, DOOM.cover)):
        edited = Game(id=game.id, name="Nuovo", executable="n.exe", cover=game.cover)
        monkeypatch.setattr(main_window, "GameDialog", fake_dialog(edited))
        window._edit_game(game)
        assert window._current_version(game).cover == expected

    assert [game.id for game in fetcher.requested] == [automatic.id]


def test_deleted_download_is_requested_again(library, fetcher, settings):
    lost = Game(name="Zelda", executable="z.exe", cover=str(fetcher.covers_dir / "1.jpg"))
    save_games(library, [lost])
    MainWindow(library, fetcher, settings)
    assert fetcher.requested == [lost]


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (True, [CELESTE]),
        (False, [DOOM, CELESTE]),
    ],
)
def test_game_is_removed_only_after_confirmation(
    library, fetcher, settings, monkeypatch, answer, expected
):
    monkeypatch.setattr(main_window, "confirm", lambda *args: answer)
    window = MainWindow(library, fetcher, settings)

    window._remove_game(DOOM)

    assert load_games(library) == expected


def test_failed_save_leaves_the_window_unchanged(library, fetcher, settings, monkeypatch):
    def fail(path, games):
        raise LibraryError("disco pieno")

    errors = []
    monkeypatch.setattr(main_window, "save_games", fail)
    monkeypatch.setattr(QMessageBox, "critical", lambda *args: errors.append(args[2]))
    window = MainWindow(library, fetcher, settings)

    window._save([])

    assert errors == ["disco pieno"]
    assert names(window) == ["Celeste", "Doom"]


def test_some_stars_keep_floating_after_the_intro(library, fetcher, settings):
    window = MainWindow(library, fetcher, settings)
    assert 0 < len(window.carousel._stars) < len(window.intro.stars())
    assert not window.carousel._stars_timer.isActive()

    window.intro.finished.emit()

    assert window.carousel._stars_timer.isActive()


def test_imported_games_are_saved_and_get_their_covers(library, fetcher, settings, monkeypatch):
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
        library, fetcher, settings, find_installed=lambda: Installed([portal, hades, doom])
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
    library, fetcher, settings, monkeypatch, tmp_path, found, expected
):
    messages = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: messages.append(args[2]))
    result = Installed(found, [tmp_path / "rotto.acf"])
    window = MainWindow(library, fetcher, settings, find_installed=lambda: result)

    window._import_games()

    assert expected in messages[0] and "rotto.acf" in messages[0]
    assert load_games(library) == [DOOM, CELESTE]


def test_language_changes_immediately_and_is_remembered(
    library, fetcher, settings, monkeypatch, tmp_path
):
    class FakeDialog:
        def __init__(self, parent, preferences):
            assert preferences == Preferences()

        def exec(self):
            return True

        def preferences(self):
            return Preferences(language="en")

    monkeypatch.setattr(main_window, "SettingsDialog", FakeDialog)
    save_games(library, [DOOM, ZELDA])
    window = MainWindow(library, fetcher, settings)
    fetcher.failed.emit(ZELDA, "Copertina non trovata")
    window.search_edit.setText("zzz")

    window._open_settings()

    assert window.heading.text() == "My games"
    assert window.add_button.text() == "Add game"
    assert window.carousel.accessibleName() == "No games match your search."
    assert window._notes == {ZELDA.id: "Looking for the cover…"}
    saved = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    assert saved.value("language") == "en"


def choose(monkeypatch, preferences):
    class FakeDialog:
        def __init__(self, parent, current):
            pass

        def exec(self):
            return True

        def preferences(self):
            return preferences

    monkeypatch.setattr(main_window, "SettingsDialog", FakeDialog)


def test_color_and_stars_change_without_restarting(library, fetcher, settings, monkeypatch):
    window = MainWindow(library, fetcher, settings)
    many = len(window.carousel._stars)
    assert ACCENTS["green"].color not in window.centralWidget().styleSheet()

    choose(monkeypatch, Preferences(accent="green", stars="few"))
    window._open_settings()
    assert accent() == ACCENTS["green"]
    assert ACCENTS["green"].color in window.centralWidget().styleSheet()
    assert 0 < len(window.carousel._stars) < many

    choose(monkeypatch, Preferences(stars="none"))
    window._open_settings()
    assert window.carousel._stars == []
    assert MainWindow(library, fetcher, settings).carousel._stars == []  # è salvato


def test_theme_changes_the_background_of_every_view(library, fetcher, settings, monkeypatch):
    save_games(library, [DOOM])
    window = MainWindow(library, fetcher, settings)
    window.resize(1000, 600)
    views = [window._show_home, window._show_library, lambda: window._open_details(DOOM)]

    def corners():
        """Un punto vuoto in basso a destra, vista per vista."""
        colors = []
        for show in views:
            show()
            colors.append(window.grab().toImage().pixelColor(960, 520).name())
        return colors

    assert corners() == ["#000000"] * 3
    choose(monkeypatch, Preferences(theme="blue", stars="none"))
    window._open_settings()
    blue = corners()
    assert len(set(blue)) == 1  # lo sfondo continua uguale da una vista all'altra
    assert blue[0] != "#000000"


@pytest.mark.parametrize(("choice", "duration"), [("full", 6000), ("short", 2500), ("off", None)])
def test_length_of_the_intro(library, fetcher, settings, choice, duration):
    settings.setValue("intro", choice)
    window = MainWindow(library, fetcher, settings)
    window.play_intro()
    assert window.intro.isHidden() is (duration is None)
    assert window.carousel._stars_timer.isActive() is (duration is None)
    if duration:
        assert window.intro._animation.duration() == duration


@pytest.fixture
def sorted_library(library):
    games = [
        Game(name="Alien", executable="a", cover="/a", categories=("Horror", "Coop")),
        Game(name="Doom", executable="steam://rungameid/2", cover="/d", categories=("horror",), favorite=True),
        Game(name="Celeste", executable="c", cover="/c"),
    ]
    save_games(library, games)
    return games


def titles(window):
    return {
        section.title: [game.name for game in section.games]
        for section in window.library.grid.sections()
    }


def visible_buttons(window):
    buttons = {
        "casa": window.home_button,
        "indietro": window.back_button,
        "categorie": window.library_button,
    }
    return [name for name, button in buttons.items() if not button.isHidden()]


def test_from_a_section_you_can_go_home_or_back(library, fetcher, settings, sorted_library):
    window = MainWindow(library, fetcher, settings)
    assert visible_buttons(window) == ["categorie"]
    window.library_button.click()
    assert window.views.currentWidget() is window.library
    assert visible_buttons(window) == ["indietro"]

    heading = window.library.grid._headings[1]
    assert heading.text == "HORROR  →"
    QTest.mouseClick(
        window.library.grid, Qt.MouseButton.LeftButton, pos=heading.rect.center()
    )
    assert window.views.currentWidget() is window.carousel
    assert names(window) == ["Alien", "Doom"]
    assert window.heading.text() == "Horror"
    assert visible_buttons(window) == ["casa", "indietro"]

    window.home_button.click()
    assert names(window) == ["Alien", "Celeste", "Doom"]
    assert window.heading.text() == "I miei giochi"
    assert visible_buttons(window) == ["categorie"]


def test_escape_goes_back_one_step_at_a_time(library, fetcher, settings, sorted_library):
    window = MainWindow(library, fetcher, settings)
    window._show_library()
    window._open_section("category:horror")

    QTest.keyClick(window.carousel, Qt.Key.Key_Escape)
    assert window.views.currentWidget() is window.library
    QTest.keyClick(window.library.grid, Qt.Key.Key_Escape)
    assert window.views.currentWidget() is window.carousel
    assert len(names(window)) == 3


def test_empty_section_returns_to_the_categories(library, fetcher, settings, sorted_library):
    window = MainWindow(library, fetcher, settings)
    window._open_section("favorites")
    assert names(window) == ["Doom"]

    window._toggle_favorite(sorted_library[1])

    assert window.views.currentWidget() is window.library
    assert visible_buttons(window) == ["indietro"]


def test_game_added_from_a_section_is_visible(
    library, fetcher, settings, sorted_library, monkeypatch
):
    monkeypatch.setattr(main_window, "GameDialog", fake_dialog(ZELDA))
    window = MainWindow(library, fetcher, settings)
    window._open_section("category:horror")

    window._add_game()

    assert window.carousel.current_game() == ZELDA
    assert window.heading.text() == "I miei giochi"


@pytest.mark.parametrize("language", ["it", "en"])
def test_hints_follow_the_view_and_fit_the_smallest_window(
    library, fetcher, settings, language
):
    set_language(language)
    window = MainWindow(library, fetcher, settings)

    def keys():
        return [hint.keys for hint in window.hints.hints()]

    home = [(Key.LEFT, Key.RIGHT), (Key.ENTER,), (Key.DETAILS,), (Key.RIGHT_CLICK,)]
    assert keys() == home

    window._show_library()
    assert keys()[0] == (Key.LEFT, Key.UP, Key.DOWN, Key.RIGHT)
    assert keys()[-1] == (Key.ESCAPE,)
    assert window.hints.sizeHint().width() - MARGIN <= window.minimumWidth()


def test_details_open_and_close_where_you_were(library, fetcher, settings, sorted_library):
    window = MainWindow(library, fetcher, settings, read_playtime=lambda _: Playtime(90))
    window._open_section("category:horror")
    window.carousel.select(1)

    QTest.keyClick(window.carousel, Qt.Key.Key_I)
    assert window.views.currentWidget() is window.details
    assert window.details.game().name == "Doom"
    assert window.details.hours.text() == "1 h 30 min"
    assert visible_buttons(window) == ["casa", "indietro"]
    assert window.search_edit.isHidden()

    QTest.keyClick(window.details.play_button, Qt.Key.Key_Escape)
    assert window.views.currentWidget() is window.carousel
    assert names(window) == ["Alien", "Doom"]
    assert window.carousel.current_game().name == "Doom"
    assert not window.search_edit.isHidden()


def test_details_stay_open_when_their_section_empties(
    library, fetcher, settings, sorted_library
):
    window = MainWindow(library, fetcher, settings, read_playtime=lambda _: None)
    window._open_section("favorites")
    window._open_details(sorted_library[1])

    window.details.favorite_button.click()

    assert window.views.currentWidget() is window.details
    assert window.details.favorite_button.text() == "Aggiungi ai preferiti"
    window.back_button.click()
    assert window.views.currentWidget() is window.library


@pytest.mark.parametrize("language", ["it", "en"])
def test_details_buttons_fit_the_smallest_window(
    library, fetcher, settings, sorted_library, language
):
    set_language(language)
    window = MainWindow(library, fetcher, settings, read_playtime=lambda _: None)
    window.resize(window.minimumWidth(), 560)
    window.show()
    window._open_details(sorted_library[0])
    window.grab()  # calcola le posizioni

    details = window.details
    for button in (details.play_button, details.favorite_button, details.edit_button):
        assert button.width() >= button.sizeHint().width()


def test_long_texts_of_the_details_are_not_cut(library, fetcher, settings, sorted_library):
    long_path = replace(sorted_library[0], executable="C:/Giochi " + "molto lunghi " * 12)
    save_games(library, [long_path])
    window = MainWindow(library, fetcher, settings)
    window.resize(window.minimumWidth(), 560)
    window.show()
    window._open_details(long_path)
    window.grab()  # calcola le posizioni

    for label in (window.details.hours, window.details.source):
        assert label.height() >= label.heightForWidth(label.width())


def test_unreadable_hours_do_not_block_the_details(
    library, fetcher, settings, sorted_library
):
    def broken(_):
        raise PlaytimeError("file rovinato")

    launched = []
    window = MainWindow(
        library, fetcher, settings, launch=launched.append, read_playtime=broken
    )
    window._open_details(sorted_library[1])
    assert window.details.hours.text() == "file rovinato"

    QTest.keyClick(window.details.play_button, Qt.Key.Key_Return)
    assert launched == [sorted_library[1].executable]


def test_editing_from_the_details_reads_the_hours_again(
    library, fetcher, settings, sorted_library, monkeypatch
):
    hours = {"steam://rungameid/1": Playtime(60)}
    window = MainWindow(library, fetcher, settings, read_playtime=hours.get)
    game = sorted_library[0]
    window._open_details(game)
    assert window.details.hours.text() == "Non si possono misurare per questo file"

    edited = replace(game, executable="steam://rungameid/1")
    monkeypatch.setattr(main_window, "GameDialog", fake_dialog(edited))
    window.details.edit_button.click()

    assert window.details.hours.text() == "1 h"
    assert window.details.source.text() == "Steam"


def test_measured_hours_appear_when_the_game_closes(
    tmp_path, library, fetcher, settings, sorted_library
):
    clock = Clock()
    running = {}
    tracker = PlayTracker(
        PlaytimeStore(tmp_path / "playtime.json"),
        running=lambda: dict(running),
        locate=lambda _: Path("/giochi/alien"),
        clock=clock,
    )
    window = MainWindow(library, fetcher, settings, launch=lambda _: None, tracker=tracker)
    window._open_details(sorted_library[0])
    assert window.details.hours.text() == "Si contano quando lo avvii da qui"
    window._settings.setValue("language", "en")
    set_language("en")
    window._retranslate()
    assert window.details.hours.text() == "Counted when you start it from here"
    set_language("it")

    window.details.play_button.click()
    running[7] = Path("/giochi/alien/alien.exe")
    for _ in range(13):  # il primo controllo lo trova, gli altri 12 contano 5 secondi
        tracker.check()
        clock.now += 5
    running.clear()
    tracker.check()

    assert window.details.hours.text() == "1 min"
    assert not window.details.last_played.isHidden()


def test_stop_asks_first_and_forces_only_if_needed(
    tmp_path, library, fetcher, settings, sorted_library, monkeypatch
):
    running, asked, questions = {}, [], []
    answers = [False, True, True]
    monkeypatch.setattr(
        main_window, "confirm", lambda *args: questions.append(args[2]) or answers.pop(0)
    )
    monkeypatch.setattr(
        main_window.QTimer, "singleShot", lambda _, __, later: waiting.append(later)
    )
    waiting = []
    tracker = PlayTracker(
        PlaytimeStore(tmp_path / "p.json"),
        running=lambda: dict(running),
        locate=lambda _: Path("/giochi/alien"),
        close=lambda pids: asked.append(("chiudi", set(pids))),
        kill=lambda pids: asked.append(("forza", set(pids))),
    )
    window = MainWindow(library, fetcher, settings, launch=lambda _: None, tracker=tracker)
    window._open_details(sorted_library[0])
    button = window.details.play_button
    button.click()
    assert button.text() == "Avvia"
    running[7] = Path("/giochi/alien/alien.exe")
    tracker.check()
    assert button.text() == "Ferma"

    button.click()  # risponde No
    assert asked == [] and waiting == []
    button.click()
    assert asked == [("chiudi", {7})]
    waiting.pop()()  # dopo 10 secondi è ancora aperto
    assert asked[1:] == [("forza", {7})]
    assert "alien.exe" in questions[-1]

    running.clear()
    tracker.check()
    assert button.text() == "Avvia"
    window._stop_if_still_open(sorted_library[0])
    assert len(questions) == 3  # si è chiuso: non chiede altro


def test_a_program_that_cannot_be_stopped_is_reported(
    tmp_path, library, fetcher, settings, monkeypatch
):
    def refuse(_):
        raise PermissionError("accesso negato")

    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[2]))
    tracker = PlayTracker(PlaytimeStore(tmp_path / "p.json"), running=dict, kill=refuse)
    window = MainWindow(library, fetcher, settings, tracker=tracker)
    assert not window._try_to_stop(DOOM, force=True)
    assert warnings == ["accesso negato"]


def test_a_game_that_does_not_start_is_not_followed(
    tmp_path, library, fetcher, settings, monkeypatch
):
    def fail(_):
        raise LaunchError("no")

    monkeypatch.setattr(QMessageBox, "warning", lambda *args: None)
    tracker = PlayTracker(
        PlaytimeStore(tmp_path / "p.json"), running=dict, locate=lambda _: tmp_path
    )
    window = MainWindow(library, fetcher, settings, launch=fail, tracker=tracker)
    window._play(DOOM)
    assert not tracker._timer.isActive()


def test_to_finish_toggle_saves_and_updates_the_categories(
    library, fetcher, settings, sorted_library
):
    window = MainWindow(library, fetcher, settings, read_playtime=lambda _: None)
    window.show()
    window._open_details(sorted_library[1])
    toggle = window.details.to_finish
    assert not toggle.isChecked()

    toggle.click()
    assert toggle.isChecked()
    assert load_games(library)[1].to_finish
    assert [game.name for game in window.library.games_in("to_finish")] == ["Doom"]

    toggle.setFocus()
    QTest.keyClick(toggle, Qt.Key.Key_Return)
    assert not toggle.isChecked()
    assert not load_games(library)[1].to_finish


def test_to_finish_toggle_goes_back_if_saving_fails(
    library, fetcher, settings, sorted_library, monkeypatch
):
    def fail(*args):
        raise LibraryError("disco pieno")

    errors = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *args: errors.append(args[2]))
    window = MainWindow(library, fetcher, settings, read_playtime=lambda _: None)
    window._open_details(sorted_library[1])
    monkeypatch.setattr(main_window, "save_games", fail)

    window.details.to_finish.click()

    assert errors == ["disco pieno"]
    assert not window.details.to_finish.isChecked()


def test_arrows_reach_every_control_of_the_details(library, fetcher, settings, sorted_library):
    window = MainWindow(library, fetcher, settings, read_playtime=lambda _: None)
    window.show()
    window.activateWindow()
    window._open_details(sorted_library[1])
    details = window.details
    assert details.focusWidget() is details.play_button

    QTest.keyClick(details.play_button, Qt.Key.Key_Left)
    assert details.focusWidget() is details.to_finish
    QTest.keyClick(details.to_finish, Qt.Key.Key_Right)
    assert details.focusWidget() is details.play_button


def test_updated_games_leave_the_section_when_coming_back_from_steam(
    library, fetcher, settings, sorted_library
):
    launched, updates = [], {2, 99}
    window = MainWindow(
        library,
        fetcher,
        settings,
        launch=launched.append,
        read_playtime=lambda _: None,
        find_updates=lambda: set(updates),
    )
    window.show()
    window._open_section("to_update")
    assert names(window) == ["Doom"]

    window._open_details(sorted_library[1])
    details = window.details
    assert not details.update_button.isHidden()
    details.update_button.setFocus()
    details.update_button.click()
    assert launched == ["steam://nav/downloads"]

    updates.clear()
    window._check_updates()  # chiamato quando la finestra torna attiva
    assert details.update_button.isHidden()
    assert details.focusWidget() is details.play_button
    window.back_button.click()
    assert window.views.currentWidget() is window.library


def test_only_steam_games_can_need_an_update(library, fetcher, settings, sorted_library):
    window = MainWindow(
        library, fetcher, settings, read_playtime=lambda _: None, find_updates=lambda: {2}
    )
    window._open_details(sorted_library[0])
    assert window.details.update_button.isHidden()


def test_coming_back_to_the_window_checks_the_updates(library, fetcher, settings, monkeypatch):
    checks = []
    window = MainWindow(library, fetcher, settings, find_updates=lambda: checks.append(1) or set())
    monkeypatch.setattr(window, "isActiveWindow", lambda: True)
    QApplication.sendEvent(window, QEvent(QEvent.Type.ActivationChange))
    assert len(checks) == 2  # all'apertura e al ritorno


def test_search_works_in_both_views(library, fetcher, settings, sorted_library):
    window = MainWindow(library, fetcher, settings)
    window.search_edit.setText("ali")
    assert names(window) == ["Alien"]
    assert titles(window) == {"Coop": ["Alien"], "Horror": ["Alien"]}


def test_favorite_is_saved_and_updates_the_view(library, fetcher, settings, sorted_library):
    window = MainWindow(library, fetcher, settings)
    window.library.choose("favorites")
    assert titles(window) == {"Preferiti": ["Doom"]}

    window._toggle_favorite(sorted_library[1])

    assert not load_games(library)[1].favorite
    assert titles(window) == {}
    assert "Nessun preferito" in window.library.grid.accessibleName()


def test_new_game_is_visible_in_both_views(
    library, fetcher, settings, sorted_library, monkeypatch
):
    monkeypatch.setattr(main_window, "GameDialog", fake_dialog(ZELDA))
    window = MainWindow(library, fetcher, settings)
    window.library.choose("category:horror")

    window._add_game()

    assert window.carousel.current_game() == ZELDA
    assert window.library.grid.current_cell().game == ZELDA


def test_cover_arrives_after_marking_the_game_as_favorite(library, fetcher, settings):
    save_games(library, [ZELDA])
    window = MainWindow(library, fetcher, settings)
    window._toggle_favorite(ZELDA)

    fetcher.found.emit(ZELDA, "/scaricate/1.jpg")

    saved = load_games(library)[0]
    assert (saved.favorite, saved.cover) == (True, "/scaricate/1.jpg")


def test_genres_are_added_once_and_never_come_back(library, fetcher, settings, monkeypatch):
    genres = FakeGenres()
    window = MainWindow(library, fetcher, settings, genre_fetcher=genres)
    assert genres.requested == [DOOM, CELESTE]
    window._replace_game(replace(DOOM, categories=("azione", "Coop"), favorite=True))

    genres.found.emit(DOOM, ("Azione", "Indie"))

    saved = load_games(library)[0]
    assert saved.categories == ("azione", "Coop", "Indie")
    assert saved.favorite

    monkeypatch.setattr(main_window, "GameDialog", fake_dialog(replace(saved, categories=())))
    window._edit_game(saved)
    assert load_games(library)[0].categories == ()
    again = FakeGenres()
    MainWindow(library, fetcher, settings, genre_fetcher=again)
    assert again.requested == [CELESTE]


def test_a_library_with_genres_only_receives_the_types(library, fetcher, settings):
    # Dalla 1.4.0: ha tolto "Indie", che non deve tornare.
    doom = replace(DOOM, categories=("Azione",), genres_added=True)
    save_games(library, [doom])
    genres = FakeGenres()
    MainWindow(library, fetcher, settings, genre_fetcher=genres)
    assert genres.requested == [doom]

    genres.found.emit(doom, ("Sparatutto",))
    assert load_games(library)[0].categories == ("Azione", "Sparatutto")
    again = FakeGenres()
    MainWindow(library, fetcher, settings, genre_fetcher=again)
    assert again.requested == []


def test_genres_of_a_game_that_changed_are_ignored(library, fetcher, settings, monkeypatch):
    genres = FakeGenres()
    window = MainWindow(library, fetcher, settings, genre_fetcher=genres)
    monkeypatch.setattr(main_window, "GameDialog", fake_dialog(replace(DOOM, name="Quake")))
    window._edit_game(DOOM)

    genres.found.emit(DOOM, ("Azione",))
    assert load_games(library)[0].categories == ()

    genres.found.emit(genres.requested[-1], ("Sparatutto",))
    assert load_games(library)[0].categories == ("Sparatutto",)


def test_sounds_follow_what_happens(library, fetcher, settings, sorted_library):
    played = []
    window = MainWindow(
        library, fetcher, settings, launch=lambda _: None, play_sound=played.append
    )
    assert played == []  # aprire il programma non è un gesto dell'utente

    window.carousel.select(1)
    window.carousel.select(1)  # già scelto
    window._open_shown_game()
    window._go_back()
    window._go_back()  # già all'inizio
    window._play(DOOM)
    assert played == ["move", "open", "back", "launch"]

    window._show_library()
    window._open_section("category:horror")
    window._show_home()
    assert [name for name in played[4:] if name != "move"] == ["open", "open", "back"]


def test_sounds_can_be_turned_off(library, fetcher, settings, monkeypatch):
    played = []
    window = MainWindow(library, fetcher, settings, play_sound=played.append)
    choose(monkeypatch, Preferences(sounds="off"))
    window._open_settings()
    window.carousel.select(1)
    assert played == []


def test_a_game_that_does_not_start_makes_no_sound(library, fetcher, settings, monkeypatch):
    def fail(executable):
        raise LaunchError("File non trovato")

    played = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: None)
    MainWindow(library, fetcher, settings, launch=fail, play_sound=played.append)._play(DOOM)
    assert played == []


def test_details_icon_opens_the_chosen_game_in_both_views(
    library, fetcher, settings, sorted_library
):
    window = MainWindow(library, fetcher, settings)
    window.show()
    for view, show in ((window.carousel, window._show_home), (window.library, window._show_library)):
        show()
        (window.carousel if view is window.carousel else window.library.grid).select(1)
        chosen = window._shown_game()
        QTest.mouseClick(window.details_button, Qt.MouseButton.LeftButton)
        assert window.details.game() == chosen
        assert not window.details_button.isVisible()
        window._go_back()


def test_details_icon_does_nothing_without_games(tmp_path, fetcher, settings):
    window = MainWindow(tmp_path / "library.json", fetcher, settings)
    window.details_button.click()
    assert window.views.currentWidget() is window.carousel
    assert window.downloads_button.isHidden()


def test_downloads_icon_is_for_steam_and_counts_the_updates(library, fetcher, settings):
    launched = []
    portal = Game(name="Portal", executable="steam://rungameid/400", cover="/mie/portal.png")
    window = MainWindow(library, fetcher, settings)
    assert window.downloads_button.isHidden()

    save_games(library, [DOOM, portal])
    window = MainWindow(
        library, fetcher, settings, launch=launched.append, find_updates=lambda: {400}
    )
    assert not window.downloads_button.isHidden()
    assert window.downloads_button.toolTip().endswith("1")
    window.downloads_button.click()
    assert launched == [STEAM_DOWNLOADS]


@pytest.mark.parametrize("language", ["it", "en"])
def test_icons_and_hints_fit_the_smallest_window(library, fetcher, settings, language):
    set_language(language)
    save_games(library, [DOOM, Game(name="Portal", executable="steam://rungameid/400", cover="/p.png")])
    window = MainWindow(library, fetcher, settings)
    window.resize(window.minimumWidth(), 560)
    window.show()
    window._show_library()
    window.grab()  # calcola le posizioni
    assert window.hints.width() >= window.hints.sizeHint().width() - MARGIN


# --- disinstallazione -----------------------------------------------------

PORTAL = Game(name="Portal 2", executable="steam://rungameid/620", cover="/mie/portal.png")
FORTNITE = Game(
    name="Fortnite",
    executable="com.epicgames.launcher://apps/a%3Ab%3AFortnite?action=launch",
    cover="/mie/fortnite.png",
)


class Uninstaller:
    """Una finestra con risposte, avvii e giochi installati simulati."""

    def __init__(self, library, fetcher, settings, monkeypatch, **options):
        save_games(library, [DOOM, FORTNITE, PORTAL])
        self.installed = {game.executable for game in (DOOM, FORTNITE, PORTAL)}
        self.launched, self.questions, self.messages = [], [], []
        self.answer = True
        monkeypatch.setattr(main_window, "confirm", self._ask)
        for kind in ("information", "warning"):
            monkeypatch.setattr(QMessageBox, kind, lambda *args: self.messages.append(args[2]))
        options.setdefault("launch", self.launched.append)
        self.window = MainWindow(
            library,
            fetcher,
            settings,
            read_playtime=lambda _: None,
            locate=lambda executable: Path("/x") if executable in self.installed else None,
            **options,
        )
        self.active = True
        monkeypatch.setattr(self.window, "isActiveWindow", lambda: self.active)

    def _ask(self, *args):
        self.questions.append(args[2])
        return self.answer

    def check(self, times=1):
        for _ in range(times):
            self.window._check_uninstalled()


@pytest.fixture
def uninstaller(library, fetcher, settings, monkeypatch):
    return Uninstaller(library, fetcher, settings, monkeypatch)


@pytest.mark.parametrize(
    "game, address, words",
    [
        (PORTAL, "steam://uninstall/620", "Steam ti chiederà"),
        (FORTNITE, "com.epicgames.launcher://store/library", "tre puntini"),
        (DOOM, "ms-settings:appsfeatures", "app di Windows"),
    ],
)
def test_uninstall_asks_first_and_opens_the_right_place(uninstaller, game, address, words):
    uninstaller.answer = False
    uninstaller.window._uninstall_game(game)
    assert f"Sei sicuro di voler disinstallare «{game.name}»?" in uninstaller.questions[0]
    assert words in uninstaller.questions[0]
    assert uninstaller.launched == []
    assert not uninstaller.window._uninstall_timer.isActive()

    uninstaller.answer = True
    uninstaller.window._uninstall_game(game)
    assert uninstaller.launched == [address]
    assert uninstaller.window._uninstall_timer.isActive()


def test_uninstall_buttons_act_on_the_shown_game(uninstaller):
    window = uninstaller.window
    uninstaller.answer = False
    window.carousel.select(2)
    window.uninstall_button.click()
    window._open_details(FORTNITE)
    assert window.uninstall_button.isHidden()  # nella scheda c'è l'altro
    window.details.uninstall_button.click()
    assert ["Portal" in uninstaller.questions[0], "Fortnite" in uninstaller.questions[1]] == [
        True,
        True,
    ]


def test_an_uninstalled_game_can_leave_the_library(uninstaller, library):
    window = uninstaller.window
    window._open_details(PORTAL)
    window.details.uninstall_button.click()
    uninstaller.check(3)
    assert len(uninstaller.questions) == 1  # è ancora installato

    uninstaller.installed.remove(PORTAL.executable)
    uninstaller.active = False
    uninstaller.check(3)
    assert len(uninstaller.questions) == 1  # l'utente è ancora in Steam

    uninstaller.active = True
    uninstaller.check()
    assert len(uninstaller.questions) == 1  # una volta sola non basta
    uninstaller.check()
    assert "non risulta installato" in uninstaller.questions[1]
    assert [game.name for game in load_games(library)] == ["Doom", "Fortnite"]
    assert window.views.currentWidget() is window.carousel
    assert not window._uninstall_timer.isActive()


def test_an_uninstalled_game_can_stay_in_the_library(uninstaller, library):
    uninstaller.window._uninstall_game(PORTAL)
    uninstaller.installed.clear()
    uninstaller.answer = False
    uninstaller.check(5)
    assert len(uninstaller.questions) == 2  # lo chiede una volta sola
    assert len(load_games(library)) == 3


def test_waiting_for_an_uninstall_ends(uninstaller):
    uninstaller.window._uninstall_game(PORTAL)
    uninstaller.check(main_window.UNINSTALL_CHECKS)
    assert not uninstaller.window._uninstall_timer.isActive()


def test_a_game_already_missing_only_leaves_the_library(uninstaller, library):
    uninstaller.installed.clear()
    uninstaller.window._uninstall_game(PORTAL)
    assert uninstaller.launched == []
    assert PORTAL not in load_games(library)


def test_a_running_game_is_not_uninstalled(uninstaller, monkeypatch):
    monkeypatch.setattr(uninstaller.window, "_is_playing", lambda _: True)
    uninstaller.window._uninstall_game(PORTAL)
    assert uninstaller.launched == uninstaller.questions == []
    assert "Prima chiudi" in uninstaller.messages[0]


def test_uninstall_error_is_shown(library, fetcher, settings, monkeypatch):
    def fail(_):
        raise LaunchError("Steam non c'è")

    uninstaller = Uninstaller(library, fetcher, settings, monkeypatch, launch=fail)
    uninstaller.window._uninstall_game(PORTAL)
    assert uninstaller.messages == ["Steam non c'è"]
    assert not uninstaller.window._uninstall_timer.isActive()
