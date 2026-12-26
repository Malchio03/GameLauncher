import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest

from launcher.models import Game
from launcher.ui.carousel import MAX_CACHED_COVERS, Carousel

GAMES = [Game(name=f"Gioco {n}", executable=f"{n}.exe") for n in range(5)]


@pytest.fixture
def carousel():
    widget = Carousel()
    widget.resize(1000, 560)
    widget.set_games(GAMES)
    return widget


def settle(carousel):
    carousel._animation.setCurrentTime(carousel._animation.duration())


def test_keys_move_and_stop_at_the_ends(carousel):
    QTest.keyClick(carousel, Qt.Key.Key_Left)
    assert carousel.current_game() == GAMES[0]
    QTest.keyClick(carousel, Qt.Key.Key_Right)
    assert carousel.current_game() == GAMES[1]
    QTest.keyClick(carousel, Qt.Key.Key_End)
    QTest.keyClick(carousel, Qt.Key.Key_Right)
    assert carousel.current_game() == GAMES[4]


def test_enter_and_double_click_launch_the_central_game(carousel):
    launched = []
    carousel.launch_requested.connect(launched.append)
    carousel.select(2)
    settle(carousel)

    QTest.keyClick(carousel, Qt.Key.Key_Return)
    QTest.mouseDClick(carousel, Qt.MouseButton.LeftButton, pos=QPoint(500, 200))

    assert launched == [GAMES[2], GAMES[2]]


def test_click_on_a_side_cover_selects_it(carousel):
    carousel.select(2)
    settle(carousel)
    side = carousel._transform(3).map(QPointF(100, 0)).toPoint()

    QTest.mouseClick(carousel, Qt.MouseButton.LeftButton, pos=side)

    assert carousel.current_game() == GAMES[3]
    assert carousel.index_at(QPointF(500, 555)) is None


def test_selection_survives_a_change_of_games(carousel):
    carousel.select(3)
    carousel.set_games(GAMES[2:])
    assert carousel.current_game() == GAMES[3]
    carousel.set_games(GAMES[:2])
    assert carousel.current_game() == GAMES[1]


def test_empty_carousel_ignores_commands(carousel):
    launched = []
    carousel.launch_requested.connect(launched.append)
    carousel.set_games([], "Vuoto")
    for key in (Qt.Key.Key_Left, Qt.Key.Key_End, Qt.Key.Key_Return):
        QTest.keyClick(carousel, key)
    carousel.grab()
    assert carousel.current_game() is None
    assert launched == []


def test_background_is_black_and_memory_is_limited(carousel):
    games = [Game(name=str(n), executable="x") for n in range(90)]
    carousel.set_games(games)
    for index in range(0, 90, 10):
        carousel.select(index)
        settle(carousel)
        image = carousel.grab().toImage()
        assert len(carousel._cache) <= MAX_CACHED_COVERS
        assert len(carousel._turned_cache) <= MAX_CACHED_COVERS
    assert image.pixelColor(2, 2) == QColor("black")
