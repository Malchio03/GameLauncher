"""Trova i giochi installati con Steam ed Epic Games, leggendo i loro file."""

import json
import os
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, unquote

from launcher.models import Game
from launcher.steam import normalize

STEAM_URL = "steam://rungameid/"
STEAM_DOWNLOADS = "steam://nav/downloads"
STEAM_UNINSTALL = "steam://uninstall/"
EPIC_URL = "com.epicgames.launcher://apps/"
EPIC_LIBRARY = "com.epicgames.launcher://store/library"

# Nei file di Steam: "chiave"  "valore", dove \" e \\ sono caratteri protetti.
_PAIR = re.compile(r'"((?:[^"\\]|\\.)*)"[ \t]+"((?:[^"\\]|\\.)*)"')
# Due dei bit di StateFlags: un gioco giocabile ma vecchio ha 6, cioè 4 + 2.
_UPDATE_REQUIRED = 2
_FULLY_INSTALLED = 4
# Componenti che Steam installa come se fossero giochi.
_STEAM_TOOLS = re.compile(r"Steamworks Common|Steam Linux Runtime|Proton \d|Proton Exp")


@dataclass
class Installed:
    """Il risultato della ricerca."""

    games: list[Game] = field(default_factory=list)
    unreadable: list[Path] = field(default_factory=list)


# --- ricerca -------------------------------------------------------------


def find_installed() -> Installed:
    """I giochi installati su questo computer."""
    result = Installed()
    steam = steam_folder()
    if steam:
        find_steam_games(steam, result)
    find_epic_games(_epic_manifests_folder(), result)
    return result


def find_steam_games(steam: Path, result: Installed) -> None:
    """Legge un file appmanifest_<id>.acf per ogni gioco, in tutti i dischi."""
    for path in _steam_manifests(steam, result):
        _read(path, _steam_game, result)


def find_epic_games(manifests: Path, result: Installed) -> None:
    """Legge un file .item, in formato JSON, per ogni installazione."""
    for path in sorted(manifests.glob("*.item")):
        _read(path, _epic_game, result)


def steam_updates(steam: Path | None = None) -> set[int]:
    """Gli id dei giochi installati che Steam deve aggiornare.

    Lo decide Steam quando è aperto: qui si legge solo l'ultima cosa che ha scritto.
    """
    steam = steam or steam_folder()
    updates = set()
    for path in _steam_manifests(steam, Installed()) if steam else []:
        try:
            values = _steam_values(path.read_text(encoding="utf-8-sig"))
            flags = int(values["stateflags"])
            if flags & _FULLY_INSTALLED and flags & _UPDATE_REQUIRED:
                updates.add(int(values["appid"]))
        except (OSError, ValueError, KeyError):
            continue  # Steam può star scrivendo il file: si rilegge la prossima volta
    return updates


def _read(path: Path, parse: Callable[[str], Game | None], result: Installed) -> None:
    """Un file rovinato viene segnalato, ma non ferma la ricerca degli altri."""
    try:
        game = parse(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        result.unreadable.append(path)
        return
    if game:
        result.games.append(game)


def _steam_manifests(steam: Path, result: Installed) -> list[Path]:
    return [
        path
        for library in _steam_libraries(steam, result)
        for path in sorted((library / "steamapps").glob("appmanifest_*.acf"))
    ]


def _steam_libraries(steam: Path, result: Installed) -> list[Path]:
    """La cartella di Steam e quelle che l'utente ha aggiunto su altri dischi."""
    folders = [steam]
    index = steam / "steamapps" / "libraryfolders.vdf"
    try:
        pairs = _pairs(index.read_text(encoding="utf-8-sig"))
        folders += [Path(value) for key, value in pairs if key == "path"]
    except FileNotFoundError:
        pass  # Steam è stato rimosso, oppure non ha ancora nessun gioco
    except (OSError, ValueError):
        result.unreadable.append(index)
    # La prima cartella compare anche nell'elenco, a volte scritta in modo diverso.
    return list({folder.resolve(): folder for folder in folders}.values())


def _steam_values(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for key, value in _pairs(text):
        values.setdefault(key.lower(), value)  # contano i primi, non quelli annidati
    return values


def _steam_game(text: str) -> Game | None:
    values = _steam_values(text)
    app_id = int(values["appid"])
    installed = int(values["stateflags"]) & _FULLY_INSTALLED
    if not installed or _STEAM_TOOLS.match(values["name"]):
        return None
    return Game(name=values["name"], executable=f"{STEAM_URL}{app_id}")


def _pairs(text: str) -> list[tuple[str, str]]:
    return [
        (key, re.sub(r"\\(.)", r"\1", value)) for key, value in _PAIR.findall(text)
    ]


def _epic_game(text: str) -> Game | None:
    data = json.loads(text)
    app_name = data["AppName"]
    is_game = "games" in data.get("AppCategories", [])
    is_addon = data.get("MainGameAppName") not in (None, "", app_name)
    if not is_game or is_addon or data.get("bIsIncompleteInstall"):
        return None
    parts = (data["CatalogNamespace"], data["CatalogItemId"], app_name)
    address = quote(":".join(parts), safe="")
    return Game(
        name=data["DisplayName"].strip(),
        executable=f"{EPIC_URL}{address}?action=launch&silent=true",
    )


# --- confronto con la libreria -------------------------------------------


def only_new(found: list[Game], library: list[Game]) -> list[Game]:
    """Toglie i giochi già in libreria, anche se aggiunti a mano."""
    known_names = {normalize(game.name) for game in library}
    known_targets = {_target(game.executable) for game in library}
    new = []
    for game in found:
        name, target = normalize(game.name), _target(game.executable)
        if target in known_targets or (name and name in known_names):
            continue
        # Solo il codice: lo stesso titolo su Steam e su Epic resta visibile due volte.
        known_targets.add(target)
        new.append(game)
    return new


def steam_app_id(executable: str) -> int | None:
    """L'id di Steam, se il gioco si avvia con un indirizzo steam://."""
    store, _, code = _target(executable).partition(":")
    return int(code) if store == "steam" and code.isdecimal() else None


def store_name(executable: str) -> str | None:
    """Il negozio che avvia il gioco, o None se è un file qualsiasi."""
    store = _target(executable).partition(":")[0]
    return {"steam": "Steam", "epic": "Epic Games"}.get(store)


def uninstall_address(executable: str) -> str | None:
    """Dove si disinstalla il gioco, o None se non viene da un negozio.

    Steam ha un indirizzo per ogni gioco; Epic no, quindi si apre la sua libreria.
    """
    app_id = steam_app_id(executable)
    if app_id is not None:
        return f"{STEAM_UNINSTALL}{app_id}"
    return EPIC_LIBRARY if store_name(executable) == "Epic Games" else None


def steam_game_folder(executable: str, steam: Path | None = None) -> Path | None:
    """La cartella in cui Steam ha installato il gioco."""
    app_id = steam_app_id(executable)
    steam = steam or steam_folder()
    if app_id is None or steam is None:
        return None
    for library in _steam_libraries(steam, Installed()):
        apps = library / "steamapps"
        try:
            text = (apps / f"appmanifest_{app_id}.acf").read_text(encoding="utf-8-sig")
            return (apps / "common" / _steam_values(text)["installdir"]).resolve()
        except (OSError, ValueError, KeyError):
            continue  # è in un'altra libreria, oppure il file è rovinato
    return None


def epic_folder(executable: str, manifests: Path | None = None) -> Path | None:
    """La cartella in cui Epic ha installato il gioco."""
    wanted = _target(executable)
    for path in (manifests or _epic_manifests_folder()).glob("*.item"):
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            if f"epic:{data['AppName'].lower()}" == wanted:
                return Path(data["InstallLocation"]).resolve()
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue  # un altro gioco, o un file rovinato: l'importazione lo segnala
    return None


def _target(executable: str) -> str:
    """Che cosa avvia davvero: "steam:620", "epic:fortnite" o il percorso del file."""
    address = _shortcut_address(executable)
    if address.lower().startswith(STEAM_URL):
        return "steam:" + address[len(STEAM_URL) :].strip("/")
    if address.lower().startswith(EPIC_URL):
        app = unquote(address[len(EPIC_URL) :].partition("?")[0])
        return "epic:" + app.rpartition(":")[2].lower()
    return address


def _shortcut_address(executable: str) -> str:
    """L'indirizzo dentro un collegamento .url creato da Steam o da Epic."""
    if not executable.lower().endswith(".url"):
        return executable
    try:
        text = Path(executable).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return executable  # collegamento sparito: resta il confronto per nome
    match = re.search(r"^URL=(.+)$", text, re.MULTILINE | re.IGNORECASE)
    return match[1].strip() if match else executable


# --- dove cercare --------------------------------------------------------


def steam_folder() -> Path | None:
    if sys.platform == "win32":
        import winreg  # esiste solo su Windows

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                return Path(winreg.QueryValueEx(key, "SteamPath")[0])
        except OSError:
            return None  # Steam non è installato
    return Path.home() / "Library/Application Support/Steam"


def _epic_manifests_folder() -> Path:
    if sys.platform == "win32":
        data = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData"))
    else:
        data = Path.home() / "Library/Application Support"
    return data / "Epic/EpicGamesLauncher/Data/Manifests"
