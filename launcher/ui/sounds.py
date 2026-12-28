"""I suoni dell'interfaccia, brevi e uno alla volta."""

import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

FOLDER = Path(__file__).parent.parent / "assets" / "sounds"
MOVE = "move"  # si passa a un altro gioco
OPEN = "open"  # si entra in una vista
BACK = "back"  # si torna indietro
LAUNCH = "launch"  # un gioco si avvia
NAMES = (MOVE, OPEN, BACK, LAUNCH)
MOVE_PAUSE_S = 0.07  # tenendo premuta una freccia, non un suono per ogni gioco


def play_file(path: Path) -> None:
    """Fa partire il suono senza aspettare che finisca."""
    if sys.platform == "win32":
        import winsound  # esiste solo su Windows

        winsound.PlaySound(
            str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT
        )
    elif sys.platform == "darwin":
        subprocess.Popen(["afplay", str(path)])


class Sounds:
    def __init__(
        self,
        play: Callable[[Path], None] = play_file,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._play = play
        self._clock = clock
        self._last = float("-inf")

    def play(self, name: str) -> None:
        now = self._clock()
        if name == MOVE and now - self._last < MOVE_PAUSE_S:
            return  # non deve nemmeno coprire un suono più importante appena partito
        self._last = now
        try:
            self._play(FOLDER / f"{name}.wav")
        except (OSError, RuntimeError):
            pass  # senza casse o cuffie il launcher deve funzionare lo stesso
