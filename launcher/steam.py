"""Ricerca delle copertine nel catalogo pubblico di Steam.

Qui ci sono solo funzioni pure: costruiscono indirizzi e interpretano risposte.
Le richieste di rete le fa launcher/ui/cover_fetcher.py.
"""

import json
import re
import unicodedata
from urllib.parse import urlencode

from launcher.i18n import tr

SEARCH_URL = "https://store.steampowered.com/api/storesearch/"
DETAILS_URL = "https://api.steampowered.com/IStoreBrowseService/GetItems/v1/"
IMAGES_URL = "https://shared.steamstatic.com/store_item_assets/"

_EDITION = re.compile(
    r"( the)?"
    r"( (definitive|complete|enhanced|deluxe|digital deluxe|gold|ultimate|special"
    r"|standard|legendary|anniversary|game of the year|goty) edition"
    r"| remastered| game of the year| goty)$"
)


class SteamResponseError(Exception):
    """Steam ha risposto in un formato inatteso."""


def search_url(name: str) -> str:
    return f"{SEARCH_URL}?{urlencode({'term': name, 'l': 'english', 'cc': 'US'})}"


def details_url(app_id: int) -> str:
    request = {
        "ids": [{"appid": app_id}],
        "context": {"language": "english", "country_code": "US"},
        "data_request": {"include_assets": True},
    }
    return f"{DETAILS_URL}?{urlencode({'input_json': json.dumps(request)})}"


def find_app_id(name: str, response: bytes) -> int | None:
    """L'id del gioco che si chiama davvero così, o None.

    Non si prende il primo risultato: cercando "Doom" il primo è un altro
    gioco della serie. Si preferisce il nome identico, poi quello che
    differisce solo per l'edizione ("Definitive Edition", "Remastered"...).
    """
    try:
        items = [(item["id"], item["name"]) for item in json.loads(response)["items"]]
        for simplify in (normalize, _without_edition):
            wanted = simplify(name)
            for app_id, title in items:
                if wanted and simplify(title) == wanted:
                    return int(app_id)
    except (ValueError, KeyError, TypeError) as error:
        raise SteamResponseError(tr("risposta di Steam non riconosciuta")) from error
    return None


def find_cover_url(response: bytes) -> str | None:
    """L'indirizzo della copertina verticale, o None se il gioco non ne ha."""
    try:
        assets = json.loads(response)["response"]["store_items"][0].get("assets", {})
        filename = assets.get("library_capsule_2x") or assets.get("library_capsule")
        if not filename:
            return None
        return IMAGES_URL + assets["asset_url_format"].replace("${FILENAME}", filename)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError) as error:
        raise SteamResponseError(tr("risposta di Steam non riconosciuta")) from error


def normalize(title: str) -> str:
    """Toglie le differenze che non contano: maiuscole, accenti, punteggiatura."""
    title = re.sub(r"[™®©'’]", "", title).replace("&", " and ")
    decomposed = unicodedata.normalize("NFKD", title.casefold())
    letters = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(re.sub(r"[\W_]+", " ", letters).split())


def _without_edition(title: str) -> str:
    title = normalize(title)
    while (shorter := _EDITION.sub("", title)) != title:
        title = shorter
    return title
