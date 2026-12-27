"""Misura le ore dei giochi avviati da qui, tranne quelli di Steam."""

import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal

from launcher.models import Game
from launcher.platforms import running_programs
from launcher.playtime import PlaytimeError, PlaytimeStore
from launcher.tracking import WAIT_FOR_START, Session, game_location

CHECK_EVERY = 5  # secondi
SAVE_EVERY = 60  # se il computer si spegne, si perde al massimo un minuto


class PlayTracker(QObject):
    updated = Signal(str)  # id del gioco con ore nuove

    def __init__(
        self,
        store: PlaytimeStore,
        running: Callable[[], dict[int, Path]] = running_programs,
        locate: Callable[[str], Path | None] = game_location,
        clock: Callable[[], float] = time.monotonic,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.store = store
        self.error = ""  # l'ultimo salvataggio non riuscito
        self._running = running
        self._locate = locate
        self._clock = clock
        self._sessions: list[Session] = []
        self._timer = QTimer(self)
        self._timer.setInterval(CHECK_EVERY * 1000)
        self._timer.timeout.connect(self.check)

    def can_measure(self, game: Game) -> bool:
        return self._locate(game.executable) is not None

    def prepare(self, game: Game) -> Session | None:
        """Da chiamare prima dell'avvio, per sapere che cosa era già aperto."""
        location = self._locate(game.executable)
        if location is None:
            return None
        try:
            already_open = frozenset(self._running())
        except OSError:
            return None
        return Session(game.id, location, already_open, self._clock() + WAIT_FOR_START)

    def start(self, session: Session) -> None:
        """Da chiamare quando il gioco è stato avviato davvero."""
        for current in self._sessions:
            if current.game_id == session.game_id:  # avviato due volte: è la stessa partita
                current.deadline = max(current.deadline, session.deadline)
                return
        self._sessions.append(session)
        self._timer.start()

    def check(self) -> None:
        try:
            running = self._running()
        except OSError:
            return  # si riprova al prossimo controllo
        now = self._clock()
        taken: set[int] = set()
        # Dall'ultima: due giochi nella stessa cartella non si contano a vicenda.
        for session in reversed(self._sessions):
            programs = session.programs_in(running) - taken
            taken |= programs
            session.check(bool(programs), now, longest=CHECK_EVERY * 3)
            if session.seconds >= SAVE_EVERY or not session.playing:
                self._save(session)
        self._sessions = [
            session
            for session in self._sessions
            if session.playing or session.seconds or now < session.deadline
        ]
        if not self._sessions:
            self._timer.stop()

    def save(self) -> None:
        """Salva le partite in corso: da chiamare prima di chiudere il launcher."""
        for session in self._sessions:
            self._save(session)

    def _save(self, session: Session) -> None:
        if not session.seconds:
            return
        try:
            self.store.add(session.game_id, session.seconds, datetime.now())
        except PlaytimeError as error:
            self.error = str(error)  # i secondi restano nella partita: si riprova
        else:
            self.error = ""
            session.seconds = 0
        self.updated.emit(session.game_id)
