from dataclasses import replace

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from launcher.models import Game
from launcher.ui.library_view import LibraryView

ALIEN = Game(name="Alien", executable="a", categories=("Horror", "Coop"))
DOOM = Game(name="Doom", executable="d", categories=("horror",), favorite=True)
CELESTE = Game(name="Celeste", executable="c")


@pytest.fixture
def view():
    view = LibraryView()
    view.resize(800, 600)  # tre copertine per riga
    view.show()
    view.set_games([DOOM, CELESTE, ALIEN], "")
    return view


def entries(view):
    items = [view.sidebar.topLevelItem(i) for i in range(view.sidebar.topLevelItemCount())]
    return [(item.text(0), item.text(1)) for item in items]


def shown(view):
    return [(s.title, [game.name for game in s.games]) for s in view.grid.sections()]


def test_sidebar_counts_the_games_of_every_category(view):
    assert entries(view) == [
        ("GIOCHI", ""),
        ("Tutti i giochi", "3"),
        ("Preferiti", "1"),
        ("Da finire", "0"),
        ("CATEGORIE", ""),
        ("Coop", "1"),
        ("Horror", "2"),
        ("Senza categoria", "1"),
    ]


def test_all_games_are_divided_into_categories(view):
    assert shown(view) == [
        ("Coop", ["Alien"]),
        ("Horror", ["Alien", "Doom"]),
        ("Senza categoria", ["Celeste"]),
    ]
    view.choose("category:horror")
    assert shown(view) == [("Horror", ["Alien", "Doom"])]


def test_without_categories_there_is_one_section(view):
    view.set_games([CELESTE], "")
    assert shown(view) == [("Tutti i giochi", ["Celeste"])]


def test_choice_survives_a_search_but_not_a_deleted_category(view):
    view.choose("category:coop")
    view.set_games([DOOM, CELESTE, ALIEN], "doom")
    assert view.chosen() == "category:coop"
    assert shown(view) == []

    view.set_games([DOOM, CELESTE], "")
    assert view.chosen() == "all"


def test_keyboard_moves_and_launches(view):
    launched = []
    view.launch_requested.connect(launched.append)
    games = [Game(name=f"Gioco {n}", executable="x") for n in range(5)]
    view.set_games(games, "")  # righe: 0 1 2 / 3 4

    for key, expected in (
        (Qt.Key.Key_Right, 1),
        (Qt.Key.Key_Down, 4),
        (Qt.Key.Key_Down, 4),
        (Qt.Key.Key_Up, 1),
        (Qt.Key.Key_End, 4),
        (Qt.Key.Key_Home, 0),
        (Qt.Key.Key_Left, 0),
    ):
        QTest.keyClick(view.grid, key)
        assert view.grid.current_cell().game == games[expected]

    QTest.keyClick(view.grid, Qt.Key.Key_Return)
    assert launched == [games[0]]


def test_only_a_double_click_on_a_cover_launches(view):
    launched = []
    view.launch_requested.connect(launched.append)
    left = Qt.MouseButton.LeftButton
    doom = next(cell for cell in view.grid._cells if cell.game == DOOM)

    QTest.mouseClick(view.grid, left, pos=doom.rect.center())
    assert view.grid.current_cell() == doom
    QTest.mouseDClick(view.grid, left, pos=QPoint(2, 2))
    assert launched == []

    QTest.mouseDClick(view.grid, left, pos=doom.rect.center())
    assert launched == [DOOM]


def test_same_copy_stays_selected_after_a_change(view):
    index = next(
        i for i, c in enumerate(view.grid._cells) if (c.game, c.section) == (ALIEN, "category:horror")
    )
    view.grid.select(index)
    view.set_games([DOOM, CELESTE, ALIEN], "")
    assert view.grid.current_cell().section == "category:horror"


def test_games_to_finish_have_their_own_section(view):
    view.set_games([DOOM, replace(ALIEN, to_finish=True)], "")
    assert ("Da finire", "1") in entries(view)
    assert shown(view)[0] == ("Da finire", ["Alien"])

    view.choose("to_finish")
    assert shown(view) == [("Da finire", ["Alien"])]
    view.set_games([DOOM], "")
    assert "Nessun gioco da finire" in view.grid.accessibleName()


def test_games_to_update_are_listed_only_when_there_are_some(view):
    assert "Da aggiornare" not in dict(entries(view))
    view.set_games([DOOM, CELESTE, ALIEN], "", {DOOM.id})
    assert ("Da aggiornare", "1") in entries(view)
    assert shown(view)[0] == ("Da aggiornare", ["Doom"])

    view.choose("to_update")
    view.set_games([DOOM, CELESTE, ALIEN], "")
    assert view.chosen() == "all"
