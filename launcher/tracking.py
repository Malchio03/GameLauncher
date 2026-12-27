"""Riconosce i programmi di un gioco e conta per quanto restano aperti."""

from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QFileInfo, QStandardPaths

from launcher.stores import epic_folder, steam_game_folder, store_name

# Un gioco può chiudere un programma e aprirne un altro: si aspetta un po'
# prima di considerarlo finito. All'inizio di più: Epic può doverlo aggiornare.
WAIT_FOR_START = 30 * 60
WAIT_AFTER_EXIT = 2 * 60


def game_location(executable: str) -> Path | None:
    """La cartella del gioco, o None se non si può sapere quali programmi seguire.

    Serve la cartella e non il file: spesso l'.exe avviato ne apre un altro,
    che è il gioco vero, e poi si chiude.
    """
    store = store_name(executable)
    if store == "Steam":
        return steam_game_folder(executable)
    if store:
        return epic_folder(executable)
    path = Path(executable)
    if path.suffix.lower() == ".lnk":
        path = Path(QFileInfo(executable).symLinkTarget() or executable)
    if path.suffix.lower() in (".lnk", ".url") or not path.exists():
        return None
    path = path.resolve()
    if path.is_dir():
        return path  # le app del Mac sono cartelle
    if path.parent not in _shared_folders():
        return path.parent
    # Sul desktop ci sono anche altri programmi: conta solo questo file.
    return None if path.suffix.lower() in (".bat", ".cmd") else path


def _shared_folders() -> set[Path]:
    """Cartelle con dentro di tutto, che non sono quelle di un gioco."""
    places = (
        QStandardPaths.StandardLocation.HomeLocation,
        QStandardPaths.StandardLocation.DesktopLocation,
        QStandardPaths.StandardLocation.DownloadLocation,
    )
    folders = {Path(QStandardPaths.writableLocation(place)).resolve() for place in places}
    return folders | {Path(folder.anchor) for folder in folders}


@dataclass
class Session:
    """Una partita, dall'avvio alla chiusura."""

    game_id: str
    location: Path
    already_open: frozenset[int]  # i programmi aperti prima dell'avvio non contano
    measured: bool  # falso per Steam, che conta le ore da solo
    deadline: float  # dopo questo momento, senza programmi aperti, è finita
    seconds: float = 0  # contati e non ancora salvati
    playing: bool = False
    _last_check: float = field(default=0, repr=False)

    def programs_in(self, running: dict[int, Path]) -> set[int]:
        return {
            pid
            for pid, program in running.items()
            if pid not in self.already_open
            and (program == self.location or self.location in program.parents)
        }

    def check(self, is_open: bool, now: float, longest: float) -> None:
        """Aggiunge il tempo passato, se il gioco era aperto anche prima.

        Un intervallo più lungo di longest vuol dire che il computer era in
        sospensione: non è tempo di gioco.
        """
        if is_open:
            elapsed = now - self._last_check
            if self.measured and self.playing and elapsed <= longest:
                self.seconds += elapsed
            self.deadline = now + WAIT_AFTER_EXIT
        self.playing = is_open
        self._last_check = now
