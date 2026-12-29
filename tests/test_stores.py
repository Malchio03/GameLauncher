"""I file hanno la stessa forma di quelli scritti da Steam e da Epic."""

import json
import sys

import pytest

from launcher.models import Game
from launcher.stores import (
    epic_folder,
    Installed,
    find_epic_games,
    find_installed,
    steam_game_folder,
    steam_updates,
    uninstall_address,
    find_steam_games,
    only_new,
    steam_app_id,
)

EPIC_ADDRESS = "com.epicgames.launcher://apps/ns%3Aitem%3ASugar?action=launch&silent=true"


def add_steam_game(library, app_id, name, flags="4"):
    folder = library / "steamapps"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"appmanifest_{app_id}.acf").write_text(
        f'"AppState"\n{{\n\t"appid"\t\t"{app_id}"\n\t"name"\t\t"{name}"\n'
        f'\t"StateFlags"\t\t"{flags}"\n\t"UserConfig"\n\t{{\n\t\t"name"\t\t"altro"\n\t}}\n}}\n',
        encoding="utf-8",
    )


def add_epic_game(folder, file_name="A", **changes):
    folder.mkdir(exist_ok=True)
    data = {
        "DisplayName": "Rocket League",
        "CatalogNamespace": "ns",
        "CatalogItemId": "item",
        "AppName": "Sugar",
        "MainGameAppName": "Sugar",
        "AppCategories": ["public", "games", "applications"],
        "bIsIncompleteInstall": False,
    }
    (folder / f"{file_name}.item").write_text(json.dumps(data | changes))


def steam_games(folder):
    result = Installed()
    find_steam_games(folder, result)
    return result


def epic_games(folder):
    result = Installed()
    find_epic_games(folder, result)
    return result


def test_steam_games_are_found_on_every_disk(tmp_path):
    steam, other = tmp_path / "Steam", tmp_path / "Disco D" / "Giochi"
    add_steam_game(steam, 620, "Portal 2")
    add_steam_game(other, 1145360, 'Hades \\"II\\" è')
    escaped = str(other).replace("\\", "\\\\")
    (steam / "steamapps" / "libraryfolders.vdf").write_text(
        f'"libraryfolders"\n{{\n"0"\n{{\n"path"\t"{str(steam)}"\n}}\n'
        f'"1"\n{{\n"path"\t"{escaped}"\n}}\n}}'.replace(
            str(steam), str(steam).replace("\\", "\\\\")
        ),
        encoding="utf-8",
    )

    found = steam_games(steam)

    assert [(game.name, game.executable) for game in found.games] == [
        ("Portal 2", "steam://rungameid/620"),
        ('Hades "II" è', "steam://rungameid/1145360"),
    ]
    assert found.unreadable == []


def test_steam_tools_and_unfinished_downloads_are_skipped(tmp_path):
    add_steam_game(tmp_path, 228980, "Steamworks Common Redistributables")
    add_steam_game(tmp_path, 1, "Proton 9.0")
    add_steam_game(tmp_path, 2, "In arrivo", flags="1026")
    add_steam_game(tmp_path, 3, "Da aggiornare", flags="6")
    add_steam_game(tmp_path, 4, "Proton Pulse")  # un gioco vero

    names = [game.name for game in steam_games(tmp_path).games]

    assert names == ["Da aggiornare", "Proton Pulse"]


def test_steam_games_that_need_an_update(tmp_path):
    add_steam_game(tmp_path, 1, "Aggiornato", flags="4")
    add_steam_game(tmp_path, 2, "Da aggiornare", flags="6")
    add_steam_game(tmp_path, 3, "Aggiornamento in corso", flags="1030")
    add_steam_game(tmp_path, 4, "Prima installazione", flags="1026")
    add_steam_game(tmp_path, 5, "Rotto", flags="boh")
    assert steam_updates(tmp_path) == {2, 3}
    assert steam_updates(tmp_path / "no") == set()


def test_epic_keeps_only_complete_games(tmp_path):
    add_epic_game(tmp_path, "gioco")
    add_epic_game(tmp_path, "aggiunta", AppName="DLC")
    add_epic_game(tmp_path, "motore", AppCategories=["public", "engines"])
    add_epic_game(tmp_path, "incompleto", bIsIncompleteInstall=True)

    found = epic_games(tmp_path)

    assert [(game.name, game.executable) for game in found.games] == [
        ("Rocket League", EPIC_ADDRESS)
    ]


def test_a_broken_file_does_not_stop_the_others(tmp_path):
    add_epic_game(tmp_path, "b")
    broken = tmp_path / "a.item"
    broken.write_text("{")
    add_steam_game(tmp_path, 620, "Portal 2")
    empty = tmp_path / "steamapps" / "appmanifest_1.acf"
    empty.touch()

    epic, steam = epic_games(tmp_path), steam_games(tmp_path)

    assert (len(epic.games), epic.unreadable) == (1, [broken])
    assert (len(steam.games), steam.unreadable) == (1, [empty])


def test_missing_stores_are_not_an_error(tmp_path):
    assert steam_games(tmp_path / "no") == epic_games(tmp_path / "no") == Installed()


@pytest.mark.parametrize(
    ("address", "found"),
    [
        ("steam://rungameid/620", "steam://rungameid/620"),
        ("com.epicgames.launcher://apps/Sugar?action=launch&silent=true", EPIC_ADDRESS),
        (EPIC_ADDRESS, EPIC_ADDRESS),
    ],
)
def test_games_added_with_a_shortcut_are_recognized(tmp_path, address, found):
    shortcut = tmp_path / "Gioco.url"
    shortcut.write_text(f"[InternetShortcut]\r\nIconIndex=0\r\nURL={address}\r\n")
    library = [Game(name="Nome cambiato", executable=str(shortcut))]

    assert only_new([Game(name="Originale", executable=found)], library) == []


def test_games_already_known_by_name_are_skipped():
    library = [Game(name="Hellblade Senua's Sacrifice", executable="C:/h.exe")]
    known = Game(name="Hellblade: Senua’s Sacrifice™", executable="steam://rungameid/1")
    first = Game(name="Hades", executable="steam://rungameid/2")
    second = Game(name="Hades", executable=EPIC_ADDRESS)
    japanese = Game(name="…", executable="steam://rungameid/3")

    found = [known, first, second, japanese]

    assert only_new(found, library) == [first, second, japanese]


def test_steam_app_id():
    assert steam_app_id("steam://rungameid/620") == 620
    assert steam_app_id(EPIC_ADDRESS) is None
    assert steam_app_id("C:/steam/gioco.exe") is None


@pytest.mark.parametrize(
    "executable, address",
    [
        ("steam://rungameid/620", "steam://uninstall/620"),
        (EPIC_ADDRESS, "com.epicgames.launcher://store/library"),
        ("C:/gioco.exe", None),
    ],
)
def test_uninstall_address(executable, address):
    assert uninstall_address(executable) == address


def test_steam_folder_of_a_game(tmp_path):
    steam = tmp_path / "Steam"
    add_steam_game(steam, 620, "Portal 2")
    path = steam / "steamapps" / "appmanifest_620.acf"
    path.write_text(path.read_text().replace('"StateFlags"', '"installdir" "Portal 2"\n"StateFlags"'))
    folder = (steam / "steamapps" / "common" / "Portal 2").resolve()

    assert steam_game_folder("steam://rungameid/620", steam) == folder
    assert steam_game_folder("steam://rungameid/1", steam) is None
    assert steam_game_folder("C:/gioco.exe", steam) is None


def test_epic_folder_of_a_game(tmp_path):
    add_epic_game(tmp_path, "altro", AppName="Altro", InstallLocation="/altro")
    add_epic_game(tmp_path, "gioco", InstallLocation=str(tmp_path / "Rocket League"))
    (tmp_path / "a.item").write_text("{")

    assert epic_folder(EPIC_ADDRESS, tmp_path) == (tmp_path / "Rocket League").resolve()
    assert epic_folder("com.epicgames.launcher://apps/Mancante", tmp_path) is None


@pytest.mark.skipif(sys.platform != "win32", reason="serve Windows")
def test_search_works_on_real_windows():
    assert isinstance(find_installed(), Installed)
