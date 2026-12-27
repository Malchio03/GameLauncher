"""La rete è sostituita: _get consegna risposte già pronte."""

import json

from launcher.models import Game
from launcher.ui.genre_fetcher import GenreFetcher

ANSWER = {"9": {"success": True, "data": {"genres": [{"id": "3", "description": "GDR"}]}}}

TAGS = b'{"response": {"store_items": [{"tags": [{"tagid": 1774}]}]}}'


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
        elif "GetItems" in url:
            on_data(TAGS)
        else:
            on_data(b'{"items": []}')

    monkeypatch.setattr(fetcher, "_get", answer)
    for game in (unknown, broken, good):
        fetcher.request(game)
    assert found == [(unknown, ()), (good, ("GDR", "Sparatutto"))]


def test_games_with_genres_only_need_the_types(monkeypatch):
    game = Game(name="Hades", executable="steam://rungameid/9", genres_added=True)
    fetcher, found, urls = GenreFetcher(), [], []
    fetcher.found.connect(lambda game, genres: found.append(genres))

    def answer(url, on_data):
        urls.append(url)
        on_data(TAGS)

    monkeypatch.setattr(fetcher, "_get", answer)
    fetcher.request(game)
    assert found == [("Sparatutto",)]
    assert len(urls) == 1 and "GetItems" in urls[0]
