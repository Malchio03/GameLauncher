"""Il file ha la stessa forma di localconfig.vdf, scritto da Steam."""

import os
from datetime import datetime

import pytest

from launcher import playtime
from launcher.playtime import Playtime, PlaytimeError, PlaytimeStore, read_playtime, steam_playtime
from launcher.ui.details_view import format_minutes

APPS = '"620"\n{\n"LastPlayed" "1700000000"\n"Playtime" "2550"\n"cloud"\n{\n"Playtime" "1"\n}\n}'


def write_account(steam, account, apps=APPS, modified=1000):
    path = steam / "userdata" / account / "config" / "localconfig.vdf"
    path.parent.mkdir(parents=True)
    path.write_text(
        '"UserLocalConfigStore"\n{\n'
        '"friends"\n{\n"620"\n{\n"name" "Un \\"amico\\" con {"\n"Playtime" "9"\n}\n}\n'
        '"Software"\n{\n"Valve"\n{\n"Steam"\n{\n"apps"\n{\n' + apps + "\n}\n}\n}\n}\n}\n",
        encoding="utf-8",
    )
    os.utime(path, (modified, modified))


def test_hours_are_read_only_from_the_block_of_the_game(tmp_path):
    write_account(tmp_path, "1")
    last_played = datetime.fromtimestamp(1700000000)
    assert steam_playtime(tmp_path, 620) == Playtime(2550, last_played)
    assert steam_playtime(tmp_path, 999) is None


def test_most_recent_account_counts(tmp_path):
    write_account(tmp_path, "1", modified=1000)
    write_account(tmp_path, "2", '"620"\n{\n"Playtime" "60"\n}', modified=2000)
    assert steam_playtime(tmp_path, 620) == Playtime(60)


def test_no_account(tmp_path):
    assert steam_playtime(tmp_path, 620) is None


@pytest.mark.parametrize("apps", ['"620"\n{\n"Playtime" "molte"\n}', '"620"\n{', "}"])
def test_broken_file_is_reported(tmp_path, apps):
    write_account(tmp_path, "1", apps)
    with pytest.raises(PlaytimeError, match="Impossibile leggere"):
        steam_playtime(tmp_path, 620)


def test_only_steam_games_have_hours(tmp_path, monkeypatch):
    write_account(tmp_path, "1")
    monkeypatch.setattr(playtime, "steam_folder", lambda: tmp_path)
    assert read_playtime("steam://rungameid/620").minutes == 2550
    assert read_playtime("C:/Giochi/620.exe") is None
    monkeypatch.setattr(playtime, "steam_folder", lambda: None)
    assert read_playtime("steam://rungameid/620") is None


@pytest.mark.parametrize(
    ("minutes", "text"),
    [(0, "Mai giocato"), (45, "45 min"), (60, "1 h"), (2550, "42 h 30 min")],
)
def test_minutes_become_hours(minutes, text):
    assert format_minutes(minutes) == text


def test_measured_hours_add_up_without_losing_seconds(tmp_path):
    store = PlaytimeStore(tmp_path / "nuova" / "playtime.json")
    assert store.read("a") is None
    store.add("a", 40, datetime(2026, 1, 1))
    store.add("b", 10, datetime(2026, 1, 1))
    store.add("a", 40, datetime(2026, 1, 2))
    assert store.read("a") == Playtime(1, datetime(2026, 1, 2))
    assert store.read("b") == Playtime(0, datetime(2026, 1, 1))


@pytest.mark.parametrize("text", ["{", "[]", '{"version": 2, "games": {}}'])
def test_broken_measured_hours_are_not_overwritten(tmp_path, text):
    path = tmp_path / "playtime.json"
    path.write_text(text)
    store = PlaytimeStore(path)
    with pytest.raises(PlaytimeError):
        store.read("a")
    with pytest.raises(PlaytimeError):
        store.add("a", 10, datetime(2026, 1, 1))
    assert path.read_text() == text
