from PySide6.QtCore import Qt
from PySide6.QtTest import QSignalSpy, QTest

from launcher.ui.intro import CREST, FADE_OUT_START, SCATTER_START, Intro


def visible_stars(intro):
    """Posizioni, in frazione della finestra, delle stelle che si vedono."""
    places = [intro._place(star) for star in intro._stars]
    return [
        (x / intro.width(), y / intro.height())
        for x, y, _, alpha in places
        if alpha > 0.05
    ]


def test_stars_start_as_a_curved_planet_and_end_all_over_the_screen():
    intro = Intro()
    intro.resize(800, 500)

    intro._set_progress(SCATTER_START)
    planet = visible_stars(intro)
    crest = min(y for x, y in planet if abs(x - 0.5) < 0.1)
    edge = min(y for x, y in planet if x < 0.1 or x > 0.9)
    assert abs(crest - CREST) < 0.02
    assert edge > crest + 0.1

    intro._set_progress(FADE_OUT_START + 0.1)
    sky = visible_stars(intro)
    assert 0.4 < sum(y < 0.5 for _, y in sky) / len(sky) < 0.6


def test_intro_can_be_skipped_and_ends_once():
    intro = Intro()
    intro.resize(400, 300)
    ended = QSignalSpy(intro.finished)
    intro.start()

    QTest.keyClick(intro, Qt.Key.Key_Space)
    QTest.keyClick(intro, Qt.Key.Key_Space)
    assert ended.wait(3000)  # molto meno dell'animazione intera

    assert ended.count() == 1
    assert intro.isHidden()
