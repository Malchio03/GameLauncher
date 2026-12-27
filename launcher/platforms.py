"""Avvio dei giochi e programmi aperti, diversi per ogni sistema operativo."""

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


def running_programs() -> dict[int, Path]:
    """I programmi aperti: numero del processo e percorso del file."""
    if sys.platform == "win32":
        return _windows_programs()
    result = subprocess.run(
        ["ps", "-axo", "pid=,comm="],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env={"LC_ALL": "en_US.UTF-8"},  # altrimenti le lettere accentate si perdono
    )
    lines = (line.split(maxsplit=1) for line in result.stdout.splitlines())
    return {int(parts[0]): Path(parts[1]) for parts in lines if len(parts) == 2}


def _windows_programs() -> dict[int, Path]:
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    # Senza questi tipi un handle a 64 bit verrebbe tagliato a 32.
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel32.QueryFullProcessImageNameW.argtypes = (
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.LPWSTR,
        wintypes.PDWORD,
    )

    pids = (wintypes.DWORD * 8192)()
    used = wintypes.DWORD()  # byte riempiti
    if not kernel32.K32EnumProcesses(pids, ctypes.sizeof(pids), ctypes.byref(used)):
        raise ctypes.WinError(ctypes.get_last_error())

    limited_information = 0x1000  # il permesso minimo: basta per il percorso
    programs = {}
    for pid in pids[: used.value // ctypes.sizeof(wintypes.DWORD)]:
        handle = kernel32.OpenProcess(limited_information, False, pid)
        if not handle:
            continue  # programmi di sistema, che non si possono leggere
        try:
            path = ctypes.create_unicode_buffer(32768)
            length = wintypes.DWORD(len(path))
            if kernel32.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(length)):
                programs[pid] = Path(path.value)
        finally:
            kernel32.CloseHandle(handle)
    return programs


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
