"""La parte comune a copertine e generi: una coda di richieste a Steam."""

from collections import deque
from collections.abc import Callable

from PySide6.QtCore import QObject, QUrl
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from launcher import steam
from launcher.i18n import tr
from launcher.models import Game
from launcher.stores import steam_app_id

TIMEOUT_MS = 15_000


class SteamFetcher(QObject):
    """Cerca un gioco alla volta, per non sommergere Steam di richieste.

    Trova l'id del gioco; che cosa farne lo decide chi la estende.
    """

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._network = QNetworkAccessManager(self)
        self._queue: deque[Game] = deque()
        self._current: Game | None = None

    def request(self, game: Game) -> None:
        self._queue.append(game)
        if self._current is None:
            self._start_next()

    # --- da completare in chi estende la classe --------------------------

    def _on_app_id(self, app_id: int) -> None:
        raise NotImplementedError

    def _on_unknown_game(self) -> None:
        raise NotImplementedError

    def _on_error(self, reason: str) -> None:
        raise NotImplementedError

    # --- coda e rete -----------------------------------------------------

    def _start_next(self) -> None:
        self._current = self._queue.popleft() if self._queue else None
        if self._current is None:
            return
        app_id = steam_app_id(self._current.executable)
        if app_id is None:
            self._get(steam.search_url(self._current.name), self._on_search)
        else:
            self._on_app_id(app_id)  # l'id è già noto: niente ricerca per nome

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
            self._on_error(tr("controlla la connessione"))
            return
        try:
            on_data(bytes(reply.readAll().data()))      # serve a leggere i dati ricevuti dalla richiesta HTTP e passarli alla funzione che deve elaborarli
        except steam.SteamResponseError as error:
            self._on_error(str(error))

    def _on_search(self, data: bytes) -> None:
        """Questa funzione viene chiamata quando Steam ha terminato la ricerca del gioco."""
        app_id = steam.find_app_id(self._current.name, data)        # data sarebbe la risposta ricevuta da steam
        if app_id is None:
            self._on_unknown_game()
        else:
            self._on_app_id(app_id)
