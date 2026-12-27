import json
from urllib.parse import parse_qs, urlparse

import pytest

from launcher.steam import (
    SteamResponseError,
    details_url,
    find_app_id,
    find_cover_url,
    find_genres,
    genres_url,
    search_url,
)


def results(*titles):
    items = [{"id": number, "name": title} for number, title in enumerate(titles, 1)]
    return json.dumps({"items": items}).encode()


@pytest.mark.parametrize(
    ("name", "titles", "expected"),
    [
        ("Doom", ["DOOM: The Dark Ages", "DOOM Eternal", "DOOM"], 3),
        ("Hollow Knight", ["Hollow Knight: Silksong", "Hollow Knight"], 2),
        ("Hollow Knight Silksong", ["Hollow Knight: Silksong"], 1),
        ("Pokemon", ["Pokémon™"], 1),
        ("Assassins Creed", ["Assassin’s Creed"], 1),
        (
            "Grand Theft Auto: Vice City",
            ["Grand Theft Auto: Vice City – The Definitive Edition"],
            1,
        ),
        ("Skyrim Special Edition", ["Skyrim Special Edition", "Skyrim"], 1),
        ("Skyrim", ["Skyrim Special Edition", "Skyrim"], 2),
        ("Portal", ["Portal 2", "Portal Soundtrack"], None),
        ("???", ["!!!"], None),
        ("Qualcosa", [], None),
    ],
)
def test_only_the_right_game_is_chosen(name, titles, expected):
    assert find_app_id(name, results(*titles)) == expected


def test_names_are_encoded_in_the_address():
    assert parse_qs(urlparse(search_url("Tom & Jerry?")).query)["term"] == ["Tom & Jerry?"]
    request = parse_qs(urlparse(details_url(620)).query)["input_json"][0]
    assert json.loads(request)["ids"] == [{"appid": 620}]


def test_cover_address_is_built_from_the_details():
    assets = {
        "asset_url_format": "steam/apps/620/${FILENAME}?t=1",
        "library_capsule": "small.jpg",
        "library_capsule_2x": "abc/big.jpg",
    }
    response = json.dumps({"response": {"store_items": [{"assets": assets}]}}).encode()
    assert find_cover_url(response).endswith("/steam/apps/620/abc/big.jpg?t=1")


def test_game_without_cover():
    assert find_cover_url(b'{"response": {"store_items": [{}]}}') is None


@pytest.mark.parametrize("response", [b"<html>", b"[]", b"{}", b'{"items": [1]}'])
def test_unexpected_responses_are_reported(response):
    with pytest.raises(SteamResponseError):
        find_app_id("Doom", response)
    with pytest.raises(SteamResponseError):
        find_cover_url(response)


def test_only_game_genres_are_kept():
    genres = [{"id": "1", "description": "Azione"}, {"id": "55", "description": "Fotoritocco"}]
    response = json.dumps({"620": {"success": True, "data": {"genres": genres}}}).encode()
    assert find_genres(response) == ("Azione",)
    assert "l=italian" in genres_url(620, "it") and "l=english" in genres_url(620, "en")


@pytest.mark.parametrize(
    "response", [b'{"1": {"success": false}}', b'{"1": {"success": true, "data": []}}']
)
def test_game_without_genres(response):
    assert find_genres(response) == ()


@pytest.mark.parametrize("response", [b"null", b"{}", b"<html>", b'{"1": {"success": true}}'])
def test_unexpected_genres_are_reported(response):
    with pytest.raises(SteamResponseError):
        find_genres(response)
