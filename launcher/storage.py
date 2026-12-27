import json
import os
from pathlib import Path

from launcher.i18n import tr
from launcher.models import Game

FORMAT_VERSION = 1

class LibraryError(Exception):
    """La libreria non può essere letta o salvata."""

def load_games(path: Path) -> list[Game]:
    """Lettura del file"""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except(OSError, UnicodeDecodeError) as error:
        raise LibraryError(tr("Impossibile leggere {path}: {error}", path=path, error=error)) from error

    try:
        data = json.loads(text)
        if data["version"] != FORMAT_VERSION:
            raise ValueError(tr("versione non supportata: {version}", version=data["version"]))
        return [Game.from_dict(item) for item in data["games"]]
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise LibraryError(
            tr("Il file {path} non è una libreria valida: {error}", path=path, error=error)
        ) from error

def write_json(path: Path, data: dict) -> None:
    """Scrive un file nuovo e solo alla fine lo mette al posto del vecchio."""
    temporary = path.with_name(path.name + ".tmp") # creazione del file temporaneo
    path.parent.mkdir(parents=True, exist_ok=True) # crea la cartella che deve contenere il file, se non esiste già
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    os.replace(temporary,path)  # quando il file temporaneo è stato scritto correttamente, viene utilizzato per sostituire il file originale

def save_games(path: Path, games: list[Game]) -> None:
    """Salva i giochi senza rischiare di lasciare un file scritto a metà."""
    data = {
        "version" : FORMAT_VERSION,
        "games" : [game.to_dict() for game in games]
    }
    try:
        write_json(path, data)
    except OSError as error:
        raise LibraryError(tr("Impossibile salvare {path}: {error}", path=path, error=error)) from error