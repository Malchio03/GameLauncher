import pytest
from PySide6.QtCore import QPointF, QRect, QSize
from PySide6.QtTest import QTest

from launcher.models import Game
from launcher.ui.carousel import Carousel
from launcher.ui.intro import Intro
from launcher.ui.stars import DRIFT, lasting_stars, star_place

SIZE = QSize(1000, 560)


@pytest.fixture
def stars():
    return lasting_stars(Intro()._stars)


@pytest.fixture
def carousel():
    widget = Carousel()
    widget.resize(SIZE)
    widget.set_games([Game(name=str(n), executable="x") for n in range(5)])
    return widget


def test_stars_start_where_the_intro_left_them_and_stay_close(stars):
    for number, star in enumerate(stars):
        start = QPointF(SIZE.width() * star.target_x, SIZE.height() * star.target_y)
        assert star_place(star, number, 0, SIZE) == start
        moved = star_place(star, number, 60, SIZE) - start
        assert abs(moved.x()) <= 2 * DRIFT and abs(moved.y()) <= 2 * DRIFT


def test_stars_are_behind_the_covers(carousel, stars):
    before = carousel.grab().toImage()
    carousel.set_stars(stars)
    after = carousel.grab().toImage()

    center = QRect(400, 60, 200, 290)  # dentro la copertina centrale
    assert after != before
    assert after.copy(center) == before.copy(center)


@pytest.mark.parametrize("active", [True, False])
def test_stars_move_only_while_the_window_is_active(carousel, stars, monkeypatch, active):
    monkeypatch.setattr(carousel, "isActiveWindow", lambda: active)
    carousel.set_stars(stars)
    carousel.show()
    carousel._move_stars()
    assert (carousel._stars_seconds > 0) is active


def test_covers_are_redrawn_only_when_they_change(carousel, stars):
    carousel.set_stars(stars)
    carousel.show()
    assert QTest.qWaitForWindowExposed(carousel)
    carousel.repaint()
    scene = carousel._scene
    assert scene is not None
    carousel.repaint()
    assert carousel._scene is scene

    carousel.select(1)
    carousel._animation.setCurrentTime(100)
    carousel.repaint()
    assert carousel._scene is not None
    assert carousel._scene is not scene
