"""Processi e orologio sono finti, tranne nell'ultima parte."""

import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

from launcher import tracking
from launcher.models import Game
from launcher.platforms import close_programs, kill_programs, running_programs
from launcher.playtime import PlaytimeError
from launcher.tracking import game_location
from launcher.ui.play_tracker import PlayTracker

ALIEN = Game(name="Alien", executable="/giochi/alien", id="alien")
DOOM = Game(name="Doom", executable="/giochi/doom", id="doom")


class FakeStore:
    def __init__(self):
        self.seconds = {}
        self.broken = False

    def add(self, game_id, seconds, played_at):
        if self.broken:
            raise PlaytimeError("disco pieno")
        assert isinstance(played_at, datetime)
        self.seconds[game_id] = self.seconds.get(game_id, 0) + seconds


class Computer:
    """Un computer finto, con i programmi aperti e il tempo che passa."""

    def __init__(self):
        self.now = 0.0
        self.programs = {}
        self.asked = []
        self.store = FakeStore()
        self.tracker = PlayTracker(
            self.store,
            running=lambda: dict(self.programs),
            locate=Path,
            clock=lambda: self.now,
            close=lambda pids: self.asked.append(("chiudi", set(pids))),
            kill=lambda pids: self.asked.append(("forza", set(pids))),
        )

    def launch(self, game):
        self.tracker.start(self.tracker.prepare(game))

    def open(self, pid, path):
        self.programs[pid] = Path(path)

    def wait(self, seconds, step=5):
        for _ in range(int(seconds / step)):
            self.now += step
            self.tracker.check()

    def followed(self):
        return [session.game_id for session in self.tracker._sessions]


@pytest.fixture
def computer():
    return Computer()


def test_counts_only_while_the_game_is_open(computer):
    computer.launch(ALIEN)
    computer.wait(300)  # Epic lo sta aggiornando
    computer.open(1, "/giochi/alien/bin/alien.exe")
    computer.open(2, "/giochi/alien 2/altro.exe")
    computer.wait(105)
    del computer.programs[1]
    computer.wait(60)

    assert computer.store.seconds == {"alien": 100}
    assert computer.followed() == ["alien"]
    computer.wait(120)
    assert computer.followed() == []
    assert not computer.tracker._timer.isActive()


def test_a_program_that_opens_the_real_game(computer):
    computer.launch(ALIEN)
    computer.open(1, "/giochi/alien/launcher.exe")
    computer.wait(15)
    computer.programs.clear()
    computer.wait(30)
    computer.open(2, "/giochi/alien/bin/gioco.exe")
    computer.wait(35)
    computer.programs.clear()
    computer.wait(5)
    assert computer.store.seconds == {"alien": 10 + 30}


def test_programs_already_open_do_not_count(computer):
    computer.open(1, "/giochi/alien/servizio.exe")
    computer.launch(ALIEN)
    computer.wait(120)
    assert computer.store.seconds == {}


def test_a_game_that_never_starts_is_forgotten(computer):
    computer.launch(ALIEN)
    computer.wait(tracking.WAIT_FOR_START, step=60)
    assert computer.followed() == []


def test_two_games_in_the_same_folder(computer):
    other = Game(name="Altro", executable=ALIEN.executable, id="altro")
    computer.launch(ALIEN)
    computer.open(1, "/giochi/alien/a.exe")
    computer.wait(65)
    del computer.programs[1]
    computer.launch(other)
    computer.open(2, "/giochi/alien/b.exe")
    computer.wait(65)
    assert computer.store.seconds == {"alien": 60, "altro": 60}


def test_launching_twice_counts_once(computer):
    computer.launch(ALIEN)
    computer.open(1, "/giochi/alien/a.exe")
    computer.wait(5)
    computer.launch(ALIEN)
    computer.wait(60)
    assert computer.store.seconds == {"alien": 60}


def test_only_the_programs_of_the_game_are_stopped(computer):
    computer.open(1, "/giochi/alien/servizio.exe")
    computer.launch(ALIEN)
    assert not computer.tracker.is_playing(ALIEN)
    computer.open(2, "/giochi/alien/alien.exe")
    computer.open(3, "/giochi/doom/doom.exe")
    computer.wait(5)
    assert computer.tracker.is_playing(ALIEN)
    assert not computer.tracker.is_playing(DOOM)

    computer.open(4, "/giochi/alien/figlio.exe")  # aperto dopo l'ultimo controllo
    computer.tracker.stop(ALIEN)
    computer.tracker.stop(ALIEN, force=True)
    computer.tracker.stop(DOOM, force=True)  # non è stato avviato da qui
    assert computer.asked == [("chiudi", {2, 4}), ("forza", {2, 4}), ("forza", set())]


def test_steam_games_are_followed_but_not_measured(computer):
    game = Game(name="Portal 2", executable="steam://rungameid/620")
    computer.tracker._locate = lambda _: Path("/giochi/portal")
    changes = []
    computer.tracker.updated.connect(changes.append)
    computer.launch(game)
    computer.open(1, "/giochi/portal/portal2.exe")
    computer.wait(120)
    assert computer.tracker.is_playing(game)
    computer.programs.clear()
    computer.wait(5)
    assert not computer.tracker.is_playing(game)
    assert computer.store.seconds == {}
    assert changes == [game.id, game.id]  # aperto e chiuso


def test_sleep_is_not_playtime(computer):
    computer.launch(ALIEN)
    computer.open(1, "/giochi/alien/a.exe")
    computer.wait(15)
    computer.wait(8 * 3600, step=8 * 3600)
    computer.wait(10)
    computer.tracker.save()
    assert computer.store.seconds == {"alien": 20}


def test_seconds_survive_a_failed_save(computer):
    computer.launch(ALIEN)
    computer.open(1, "/giochi/alien/a.exe")
    computer.store.broken = True
    computer.wait(65)
    assert computer.tracker.error == "disco pieno"
    computer.programs.clear()
    computer.wait(300)

    computer.store.broken = False
    computer.wait(5)
    assert computer.store.seconds == {"alien": 60}
    assert computer.tracker.error == ""
    assert computer.followed() == []


# --- file e processi veri ------------------------------------------------


def test_location_of_a_file(tmp_path, monkeypatch):
    folder = tmp_path.resolve() / "Doom"
    folder.mkdir()
    game, script, link = folder / "doom.exe", folder / "doom.bat", folder / "doom.url"
    for path in (game, script):
        path.touch()
    link.write_text("[InternetShortcut]\nURL=https://example.com\n")

    assert game_location(str(game)) == folder
    assert game_location(str(link)) is None
    assert game_location(str(folder / "sparito.exe")) is None
    assert game_location("steam://rungameid/620") is None

    monkeypatch.setattr(tracking, "_shared_folders", lambda: {folder})  # come il desktop
    assert game_location(str(game)) == game
    assert game_location(str(script)) is None


def test_a_real_program_is_recognized(tmp_path):
    name, args = "sleep", ["60"]
    if sys.platform == "win32":
        name, args = "ping.exe", ["-n", "60", "127.0.0.1"]
    game = tmp_path / "Il mio gioco è" / name
    game.parent.mkdir()
    shutil.copy(shutil.which(name), game)
    if sys.platform == "darwin":  # il Mac chiude le copie dei suoi programmi non rifirmate
        subprocess.run(["codesign", "-f", "-s", "-", game], check=True, capture_output=True)
    tracker = PlayTracker(FakeStore())
    session = tracker.prepare(Game(name="Gioco", executable=str(game)))
    assert os.getpid() in session.already_open

    process = subprocess.Popen([game, *args], stdout=subprocess.DEVNULL)
    try:
        deadline = time.monotonic() + 10
        found = set()
        while not found and time.monotonic() < deadline:
            found = session.programs_in(running_programs())
        assert found == {process.pid}
        kill_programs(found)
        process.wait(timeout=10)
        assert session.programs_in(running_programs()) == set()
        kill_programs(found)  # non c'è più: non è un errore
    finally:
        process.kill()
        process.wait()


@pytest.mark.skipif(sys.platform != "win32", reason="serve Windows")
def test_windows_program_is_asked_to_close():
    code = (
        "import tkinter; w = tkinter.Tk(); w.after(0, lambda: print('pronta', flush=True));"
        "w.mainloop(); print('chiusa bene')"
    )
    process = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    try:
        assert process.stdout.readline().strip() == "pronta"
        deadline = time.monotonic() + 15
        while process.poll() is None and time.monotonic() < deadline:
            close_programs([process.pid])  # la finestra può comparire un attimo dopo
            time.sleep(0.2)
        assert process.poll() == 0
        assert "chiusa bene" in process.stdout.read()
    finally:
        process.kill()
        process.wait()


@pytest.mark.skipif(sys.platform != "win32", reason="serve Windows")
def test_windows_shortcut_leads_to_the_folder_of_the_game(tmp_path):
    game = tmp_path / "Doom" / "doom.exe"
    game.parent.mkdir()
    game.touch()
    link = tmp_path / "Doom.lnk"
    script = (
        "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:LINK);"
        "$s.TargetPath = $env:TARGET; $s.Save()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        check=True,
        env={**os.environ, "LINK": str(link), "TARGET": str(game)},
    )
    assert game_location(str(link)) == game.parent.resolve()
