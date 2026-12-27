"""Le ore di gioco: quelle di Steam e quelle misurate da questo programma."""

import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from launcher.i18n import tr
from launcher.storage import write_json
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
    """Le ore contate da Steam, o None se non le ha registrate."""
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


class PlaytimeStore:
    """Le ore misurate da noi, in un file separato dalla libreria.

    Si salvano i secondi: arrotondando ogni partita ai minuti se ne perderebbero.
    """

    def __init__(self, path: Path) -> None:
        self._path = path

    def read(self, game_id: str) -> Playtime | None:
        entry = self._load().get(game_id)
        if entry is None:
            return None
        seconds, last_played = entry
        return Playtime(int(seconds // 60), last_played)

    def add(self, game_id: str, seconds: float, played_at: datetime) -> None:
        games = self._load()  # se è rovinato si ferma qui, senza sovrascriverlo
        previous = games[game_id][0] if game_id in games else 0
        games[game_id] = (previous + seconds, played_at)
        data = {
            key: {"seconds": round(total, 1), "last_played": last.isoformat(timespec="seconds")}
            for key, (total, last) in games.items()
        }
        try:
            write_json(self._path, {"version": 1, "games": data})
        except OSError as error:
            raise PlaytimeError(
                tr("Impossibile salvare {path}: {error}", path=self._path, error=error)
            ) from error

    def _load(self) -> dict[str, tuple[float, datetime]]:
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            if data["version"] != 1:
                raise ValueError(tr("versione non supportata: {version}", version=data["version"]))
            return {
                key: (float(entry["seconds"]), datetime.fromisoformat(entry["last_played"]))
                for key, entry in data["games"].items()
            }
        except FileNotFoundError:
            return {}
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            raise PlaytimeError(
                tr("Impossibile leggere {path}: {error}", path=self._path, error=error)
            ) from error
