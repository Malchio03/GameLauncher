"""Scarica le copertine in sottofondo, senza bloccare l'interfaccia."""

from collections import deque
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtGui import QImage
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from launcher import steam
from launcher.i18n import tr
from launcher.models import Game
from launcher.stores import steam_app_id

TIMEOUT_MS = 15_000

class CoverFetcher(QObject):
    """Cerca una copertina alla volta, per non sommergere Steam di richieste."""
    found = Signal(object, str)
    failed = Signal(object, str)

    def __init__(self, covers_dir: Path, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.covers_dir = covers_dir
        self._network = QNetworkAccessManager(self)
        self._queue: deque[Game] = deque()
        self._current: Game | None = None

    def request(self, game: Game) -> None:
        self._queue.append(game)
        if self._current is None:
            self._start_next()

    def _start_next(self) -> None:
        self._current = self._queue.popleft() if self._queue else None
        if self._current is None:
            return
        app_id = steam_app_id(self._current.executable)
        if app_id is None:
            self._get(steam.search_url(self._current.name), self._on_search)
        else:
            self._request_details(app_id)  # l'id è già noto: niente ricerca per nome

    def _get(self, url: str, on_data: Callable[[bytes], None]) -> None:
        """È il metodo che effettua materialmente una richiesta HTTP."""
        request = QNetworkRequest(QUrl(url))
        request.setHeader(
            QNetworkRequest.KnownHeaders.UserAgentHeader, "game-launcher"
        )
        request.setTransferTimeout(TIMEOUT_MS)
        reply = self._network.get(request)
        reply.finished.connect(lambda: self._on_finished(reply, on_data))

    def _on_finished(self, reply: QNetworkReply, on_data: Callable[[bytes], None]) -> None:
        """Viene eseguito quando una richiesta Internet è terminata."""
        reply.deleteLater()
        if reply.error() != QNetworkReply.NetworkError.NoError:
            self._fail(tr("Copertina non scaricata: controlla la connessione"))
            return
        try:
            on_data(bytes(reply.readAll().data()))      # serve a leggere i dati ricevuti dalla richiesta HTTP e passarli alla funzione che deve elaborarli
        except steam.SteamResponseError as error:
            self._fail(tr("Copertina non scaricata: {error}", error=error))
        except OSError as error:
            self._fail(tr("Copertina non salvata: {error}", error=error))

    def _on_search(self, data: bytes) -> None:
        """Questa funzione viene chiamata quando Steam ha terminato la ricerca del gioco."""
        app_id = steam.find_app_id(self._current.name, data)        # data sarebbe la risposta ricevuta da steam
        if app_id is None:
            self._fail(tr("Copertina non trovata: controlla il nome o scegli un'immagine"))
            return
        # se il gioco è stato trovato, bisogna recuperare i suoi dettagli
        self._request_details(app_id)

    def _request_details(self, app_id: int) -> None:
        self._get(steam.details_url(app_id), lambda data: self._on_details(app_id, data))

    def _on_details(self, app_id: int, data: bytes) -> None:
        """recupera l'indirizzo della copertina"""
        url = steam.find_cover_url(data)
        if url is None:
            self._fail(tr("Steam non ha una copertina per questo gioco"))
            return
        self._get(url, lambda data: self._on_image(app_id, data))

    def _on_image(self, app_id: int, data: bytes) -> None:
        """verificare e salvare la copertina"""
        if QImage.fromData(data).isNull():
            self._fail(tr("Copertina non scaricata: immagine non valida"))
            return
        path = self.covers_dir / f"{app_id}.jpg"        # costruisce il percorso in cui salvare la copertina
        self.covers_dir.mkdir(parents=True, exist_ok=True)      # crea la cartella delle copertine se non esiste già
        path.write_bytes(data)
        game = self._current
        self._start_next()
        self.found.emit(game, str(path))

    def _fail(self, reason: str) -> None:
        game = self._current
        self._start_next()
        self.failed.emit(game, reason)
