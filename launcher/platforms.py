"""Avvio dei giochi e programmi aperti, diversi per ogni sistema operativo."""

import os
import signal
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

from launcher.i18n import tr


# Gli unici indirizzi accettati: un indirizzo qualsiasi potrebbe aprire altri programmi.
STORE_ADDRESSES = ("steam://", "com.epicgames.launcher://")
WINDOWS_APPS = "ms-settings:appsfeatures"  # l'elenco delle app installate


class LaunchError(Exception):
    """Il gioco non può essere avviato."""


def launch_game(executable: str) -> None:
    """Avvia il gioco e ritorna subito, senza aspettare che venga chiuso."""
    if executable.lower().startswith(STORE_ADDRESSES) or executable == WINDOWS_APPS:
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
    kernel32.GetExitCodeProcess.argtypes = (wintypes.HANDLE, wintypes.LPDWORD)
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
    still_active = 259  # il codice di uscita di chi non è ancora uscito
    programs = {}
    for pid in pids[: used.value // ctypes.sizeof(wintypes.DWORD)]:
        handle = kernel32.OpenProcess(limited_information, False, pid)
        if not handle:
            continue  # programmi di sistema, che non si possono leggere
        try:
            # Un programma chiuso resta nell'elenco finché qualcuno, come Steam, lo osserva.
            code = wintypes.DWORD()
            kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            if code.value != still_active:
                continue
            path = ctypes.create_unicode_buffer(32768)
            length = wintypes.DWORD(len(path))
            if kernel32.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(length)):
                programs[pid] = Path(path.value)
        finally:
            kernel32.CloseHandle(handle)
    return programs


def close_programs(pids: Iterable[int]) -> None:
    """Chiede ai programmi di chiudersi, come la X della finestra: possono rifiutare."""
    if sys.platform == "win32":
        _close_windows_of(set(pids))
    else:
        _signal(pids, signal.SIGTERM)


def kill_programs(pids: Iterable[int]) -> None:
    """Chiude i programmi subito, senza lasciarli salvare."""
    # Su Windows SIGKILL non esiste, e SIGTERM termina il programma all'istante.
    _signal(pids, signal.SIGTERM if sys.platform == "win32" else signal.SIGKILL)


def _signal(pids: Iterable[int], number: int) -> None:
    refused = {}
    for pid in pids:
        try:
            os.kill(pid, number)
        except PermissionError as error:
            refused[pid] = error  # si prova comunque con gli altri
        except OSError:
            pass  # si è chiuso da solo nel frattempo
    if refused:
        # Windows nega l'accesso anche ai programmi appena chiusi: quelli non contano.
        still_open = running_programs()
        for pid, error in refused.items():
            if pid in still_open:
                raise error


def _close_windows_of(pids: set[int]) -> None:
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    visitor_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = (visitor_type, wintypes.LPARAM)
    user32.IsWindowVisible.argtypes = (wintypes.HWND,)
    user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, wintypes.LPDWORD)
    user32.PostMessageW.argtypes = (
        wintypes.HWND,
        wintypes.UINT,
        wintypes.WPARAM,
        wintypes.LPARAM,
    )
    close_message = 0x0010  # WM_CLOSE

    @visitor_type
    def visit(window, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value in pids and user32.IsWindowVisible(window):
            user32.PostMessageW(window, close_message, 0, 0)
        return True  # continua con la finestra successiva

    user32.EnumWindows(visit, 0)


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
