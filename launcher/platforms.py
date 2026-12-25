"""Avvio dei giochi: l'unico modulo che dipende dal sistema operativo."""

import os
import subprocess
import sys
from pathlib import Path


class LaunchError(Exception):
    """Il gioco non può essere avviato."""


def launch_game(executable: str) -> None:
    """Avvia il gioco e ritorna subito, senza aspettare che venga chiuso."""
    path = Path(executable)
    if not path.exists():
        raise LaunchError(f"File non trovato: {path}")

    try:
        if sys.platform == "win32":
            # Come un doppio clic in Esplora file: gestisce anche i collegamenti
            # .lnk e i giochi che chiedono i permessi di amministratore.
            # cwd serve ai giochi che cercano i propri file nella loro cartella.
            os.startfile(path, cwd=path.parent)
        elif sys.platform == "darwin":
            # "open" termina subito, quindi possiamo controllarne l'esito.
            subprocess.run(
                ["open", str(path)], check=True, capture_output=True, text=True
            )
        else:
            subprocess.Popen([str(path)], cwd=path.parent, start_new_session=True)
    except subprocess.CalledProcessError as error:
        raise LaunchError(error.stderr.strip() or str(error)) from error
    except OSError as error:
        raise LaunchError(str(error)) from error
