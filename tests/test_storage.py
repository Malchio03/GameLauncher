import pytest

from launcher.models import Game
from launcher.storage import LibraryError, load_games, save_games


def test_missing_file_is_an_empty_library(tmp_path):
    assert load_games(tmp_path / "library.json") == []


def test_saved_games_are_read_back_identical(tmp_path):
    path = tmp_path / "nuova cartella" / "library.json"
    games = [
        Game(name="Pokémon", executable=r"C:\Giochi\Pokémon\game.exe"),
        Game(name="Doom", executable="/games/doom", cover="/covers/doom.png"),
        Game(name="Hades", executable="h", categories=("Azione", "Coop"), favorite=True, to_finish=True),
    ]

    save_games(path, games)

    assert load_games(path) == games
    assert [file.name for file in path.parent.iterdir()] == ["library.json"]


@pytest.mark.parametrize(
    "content",
    [
        "{ non è json",
        "[]",
        '{"version": 99, "games": []}',
        '{"version": 1, "games": [{"id": "1", "name": "Senza file"}]}',
        '{"version": 1, "games": [{"id": "1", "name": "", "executable": "x"}]}',
        '{"version": 1, "games": ["testo"]}',
        '{"version": 1, "games": [{"id": "1", "name": "a", "executable": "x", "categories": "Horror"}]}',
        '{"version": 1, "games": [{"id": "1", "name": "a", "executable": "x", "categories": [""]}]}',
        '{"version": 1, "games": [{"id": "1", "name": "a", "executable": "x", "favorite": "no"}]}',
        '{"version": 1, "games": [{"id": "1", "name": "a", "executable": "x", "to_finish": "no"}]}',
    ],
)
def test_invalid_library_is_reported_and_left_untouched(tmp_path, content):
    path = tmp_path / "library.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(LibraryError):
        load_games(path)

    assert path.read_text(encoding="utf-8") == content


def test_failed_save_keeps_the_previous_library(tmp_path, monkeypatch):
    path = tmp_path / "library.json"
    original = [Game(name="Doom", executable="doom.exe")]
    save_games(path, original)

    def fail(*args):
        raise OSError("disco pieno")

    monkeypatch.setattr("launcher.storage.os.replace", fail)
    with pytest.raises(LibraryError):
        save_games(path, [])

    assert load_games(path) == original


def test_library_saved_before_categories_still_opens(tmp_path):
    path = tmp_path / "library.json"
    path.write_text(
        '{"version": 1, "games": [{"id": "1", "name": "Doom", "executable": "x", "cover": null}]}'
    )
    assert load_games(path) == [Game(id="1", name="Doom", executable="x")]


@pytest.mark.parametrize("written", ["Da finire", "da finire", "To finish"])
def test_to_finish_written_by_hand_becomes_the_toggle(tmp_path, written):
    path = tmp_path / "library.json"
    save_games(path, [Game(id="1", name="Doom", executable="x", categories=("Azione", written))])
    assert load_games(path) == [
        Game(id="1", name="Doom", executable="x", categories=("Azione",), to_finish=True)
    ]
