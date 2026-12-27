"""Avvio dei giochi: l'unico modulo che dipende dal sistema operativo."""

import os
import subprocess
import sys
from pathlib import Path

from launcher.i18n import tr


# Gli unici indirizzi accettati: un indirizzo qualsiasi potrebbe aprire altri programmi.
STORE_ADDRESSES = ("steam://", "com.epicgames.launcher://")


class LaunchError(Exception):
    """Il gioco non può essere avviato."""


def launch_game(executable: str) -> None:
    """Avvia il gioco e ritorna subito, senza aspettare che venga chiuso."""
    if executable.lower().startswith(STORE_ADDRESSES):
        _start(executable, None)
        return
    path = Path(executable)
    if not path.exists():
        raise LaunchError(tr("File non trovato: {path}", path=path))
    _start(path, path.parent)


def _start(target: str | Path, folder: Path | None) -> None:
    try:
        if sys.platform == "win32":
            # Come un doppio clic in Esplora file: gestisce anche i collegamenti
            # .lnk e i giochi che chiedono i permessi di amministratore.
            # cwd serve ai giochi che cercano i propri file nella loro cartella.
            os.startfile(target, **({"cwd": folder} if folder else {}))
        elif sys.platform == "darwin":
            # "open" termina subito, quindi possiamo controllarne l'esito.
            subprocess.run(
                ["open", str(target)], check=True, capture_output=True, text=True
            )
        else:
            command = [str(target)] if folder else ["xdg-open", str(target)]
            subprocess.Popen(command, cwd=folder, start_new_session=True)
    except subprocess.CalledProcessError as error:
        raise LaunchError(error.stderr.strip() or str(error)) from error
    except OSError as error:
        raise LaunchError(str(error)) from error
