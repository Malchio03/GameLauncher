"""Il sistema operativo è simulato, tranne nell'ultimo test, che gira solo su Windows."""

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from launcher import platforms
from launcher.platforms import WINDOWS_APPS, LaunchError, launch_game


@pytest.fixture
def executable(tmp_path):
    path = tmp_path / "Il mio gioco.exe"
    path.touch()
    return path


def test_missing_file_is_reported(tmp_path):
    with pytest.raises(LaunchError, match="File non trovato"):
        launch_game(str(tmp_path / "sparito.exe"))


def test_windows_starts_the_game_in_its_own_folder(executable, monkeypatch):
    calls = []
    monkeypatch.setattr(platforms.sys, "platform", "win32")
    monkeypatch.setattr(
        os, "startfile", lambda path, cwd: calls.append((path, cwd)), raising=False
    )

    launch_game(str(executable))

    assert calls == [(executable, executable.parent)]


@pytest.mark.parametrize(
    "address", ["steam://rungameid/620", "com.epicgames.launcher://apps/a%3Ab%3Ac?x=1", WINDOWS_APPS]
)
def test_store_address_is_opened_unchanged(address, monkeypatch):
    calls = []
    monkeypatch.setattr(platforms.sys, "platform", "win32")
    monkeypatch.setattr(os, "startfile", calls.append, raising=False)

    launch_game(address)

    assert calls == [address]


@pytest.mark.parametrize("address", ["https://example.com", "ms-settings:display"])
def test_other_addresses_are_refused(address):
    with pytest.raises(LaunchError, match="File non trovato"):
        launch_game(address)


def test_windows_error_becomes_a_launch_error(executable, monkeypatch):
    def refuse(path, cwd):
        raise OSError("operazione annullata dall'utente")

    monkeypatch.setattr(platforms.sys, "platform", "win32")
    monkeypatch.setattr(os, "startfile", refuse, raising=False)

    with pytest.raises(LaunchError, match="annullata"):
        launch_game(str(executable))


def test_macos_error_message_is_shown(executable, monkeypatch):
    def fail(command, **kwargs):
        raise subprocess.CalledProcessError(1, command, stderr="nessuna app adatta\n")

    monkeypatch.setattr(platforms.sys, "platform", "darwin")
    monkeypatch.setattr(subprocess, "run", fail)

    with pytest.raises(LaunchError, match="nessuna app adatta"):
        launch_game(str(executable))


@pytest.mark.parametrize(("open_programs", "reported"), [({7: Path("gioco")}, True), ({}, False)])
def test_refusal_counts_only_if_the_program_is_still_open(monkeypatch, open_programs, reported):
    asked = []

    def refuse(pid, _):
        asked.append(pid)
        raise PermissionError("accesso negato")

    monkeypatch.setattr(os, "kill", refuse)
    monkeypatch.setattr(platforms, "running_programs", lambda: open_programs)
    if reported:
        with pytest.raises(PermissionError):
            platforms.kill_programs([7, 8])
    else:
        platforms.kill_programs([7, 8])
    assert asked == [7, 8]


@pytest.mark.skipif(sys.platform != "win32", reason="serve Windows")
def test_windows_really_starts_a_program(tmp_path):
    folder = tmp_path / "Il mio gioco"
    folder.mkdir()
    program = folder / "gioco.bat"
    # "cd" scrive la cartella di lavoro: deve essere quella del gioco.
    program.write_text("@echo off\ncd > partito.tmp\nmove partito.tmp partito.txt\nexit\n")

    launch_game(str(program))

    result = folder / "partito.txt"
    deadline = time.monotonic() + 15
    while not result.exists() and time.monotonic() < deadline:
        time.sleep(0.1)
    assert Path(result.read_text().strip()).samefile(folder)
