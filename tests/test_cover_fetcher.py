"""La rete è sostituita: _get consegna risposte già pronte."""

import json

import pytest
from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QImage

from launcher.models import Game
from launcher.ui.cover_fetcher import CoverFetcher

DOOM = Game(name="Doom", executable="doom.exe")
UNKNOWN = Game(name="Sconosciuto", executable="x.exe")
DETAILS = {
    "response": {
        "store_items": [
            {"assets": {"asset_url_format": "7/${FILENAME}", "library_capsule": "c.jpg"}}
        ]
    }
}


def picture():
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image = QImage(2, 3, QImage.Format.Format_RGB32)
    image.fill(0)
    image.save(buffer, "PNG")
    return bytes(buffer.data().data())


@pytest.fixture
def run(tmp_path, monkeypatch):
    def run(games, image):
        pending, events = [], []
        fetcher = CoverFetcher(tmp_path / "covers")
        monkeypatch.setattr(fetcher, "_get", lambda *call: pending.append(call))
        fetcher.found.connect(lambda game, path: events.append((game, path)))
        fetcher.failed.connect(lambda game, reason: events.append((game, reason)))
        for game in games:
            fetcher.request(game)
        while pending:
            assert len(pending) == 1  # una richiesta alla volta
            url, on_data = pending.pop()
            if "storesearch" in url:
                on_data(json.dumps({"items": [{"id": 7, "name": "DOOM"}]}).encode())
            elif "GetItems" in url:
                on_data(json.dumps(DETAILS).encode())
            else:
                on_data(image)
        return events

    return run


def test_queue_continues_after_a_game_is_not_found(run, tmp_path):
    events = run([UNKNOWN, DOOM], picture())
    cover = tmp_path / "covers" / "7.jpg"
    assert events[0][0] == UNKNOWN and "non trovata" in events[0][1]
    assert events[1] == (DOOM, str(cover))
    assert cover.read_bytes() == picture()


def test_invalid_image_is_not_saved(run, tmp_path):
    events = run([DOOM], b"<html>")
    assert "non valida" in events[0][1]
    assert not (tmp_path / "covers").exists()


def test_steam_game_is_not_searched_by_name(run, tmp_path):
    game = Game(name="Nome cambiato", executable="steam://rungameid/9")
    assert run([game], picture()) == [(game, str(tmp_path / "covers" / "9.jpg"))]
