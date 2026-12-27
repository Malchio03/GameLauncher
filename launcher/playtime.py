"""Le ore di gioco, lette dai file che Steam tiene su questo computer."""

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from launcher.i18n import tr
from launcher.stores import steam_app_id, steam_folder

# Nei file di Steam ci sono solo testi tra virgolette e parentesi graffe.
_TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|([{}])')
_APPS = ("userlocalconfigstore", "software", "valve", "steam", "apps")


class PlaytimeError(Exception):
    """Il file con le ore di gioco non può essere letto."""


@dataclass(frozen=True)
class Playtime:
    minutes: int
    last_played: datetime | None = None


def read_playtime(executable: str) -> Playtime | None:
    """Le ore di un gioco, o None se nessuno le ha registrate."""
    app_id = steam_app_id(executable)
    steam = steam_folder()
    if app_id is None or steam is None:
        return None
    return steam_playtime(steam, app_id)


def steam_playtime(steam: Path, app_id: int) -> Playtime | None:
    try:
        # Una cartella per ogni account: conta quello usato più di recente.
        files = (steam / "userdata").glob("*/config/localconfig.vdf")
        path = max(files, key=lambda file: file.stat().st_mtime, default=None)
        if path is None:
            return None
        values = _values(path.read_text(encoding="utf-8-sig"), (*_APPS, str(app_id)))
        if not values:
            return None
        last_played = int(values.get("lastplayed", 0))
        return Playtime(
            minutes=int(values.get("playtime", 0)),
            last_played=datetime.fromtimestamp(last_played) if last_played else None,
        )
    except (OSError, ValueError, OverflowError) as error:
        raise PlaytimeError(
            tr("Impossibile leggere le ore di Steam: {error}", error=error)
        ) from error


def _values(text: str, wanted: tuple[str, ...]) -> dict[str, str]:
    """I valori scritti direttamente nel blocco che si trova in quel percorso."""
    values: dict[str, str] = {}
    path: list[str] = []  # i blocchi aperti in questo punto del file
    name: str | None = None  # un testo di cui non si sa ancora se è chiave o blocco
    for token in _TOKEN.finditer(text):
        if token[2] == "{":
            path.append(name or "")
            name = None
        elif token[2] == "}":
            if not path:
                raise ValueError(tr("parentesi non corrispondenti"))
            path.pop()
            name = None
        elif name is None:
            name = token[1].lower()
        else:
            if tuple(path) == wanted:
                values[name] = token[1]
            name = None
    if path:
        raise ValueError(tr("parentesi non corrispondenti"))
    return values
