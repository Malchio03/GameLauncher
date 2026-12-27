"""La rete è sostituita: _get consegna risposte già pronte."""

import json

from launcher.models import Game
from launcher.ui.genre_fetcher import GenreFetcher

ANSWER = {"9": {"success": True, "data": {"genres": [{"id": "3", "description": "GDR"}]}}}


def test_queue_continues_after_errors_and_unknown_games(monkeypatch):
    unknown = Game(name="Sconosciuto", executable="x.exe")
    broken = Game(name="Rotto", executable="steam://rungameid/8")
    good = Game(name="Hades", executable="steam://rungameid/9")
    fetcher, found = GenreFetcher(), []
    fetcher.found.connect(lambda game, genres: found.append((game, genres)))

    def answer(url, on_data):
        if "appids=8" in url:
            fetcher._on_error("rete assente")
        elif "appids=9" in url:
            on_data(json.dumps(ANSWER).encode())
        else:
            on_data(b'{"items": []}')

    monkeypatch.setattr(fetcher, "_get", answer)
    for game in (unknown, broken, good):
        fetcher.request(game)
    assert found == [(unknown, ()), (good, ("GDR",))]
