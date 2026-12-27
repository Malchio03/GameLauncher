"""Chiede a Steam i generi dei giochi, in sottofondo."""

from PySide6.QtCore import Signal

from launcher import steam
from launcher.i18n import current_language
from launcher.ui.steam_fetcher import SteamFetcher


class GenreFetcher(SteamFetcher):
    found = Signal(object, object)  # gioco, tupla di generi (vuota se non ne ha)

    def _on_app_id(self, app_id: int) -> None:
        if self._current.genres_added:
            self._ask_types(app_id, ())  # i generi li ha già: mancano solo i tipi
            return
        url = steam.genres_url(app_id, current_language())
        self._get(url, lambda data: self._ask_types(app_id, steam.find_genres(data)))

    def _ask_types(self, app_id: int, genres: tuple[str, ...]) -> None:
        url = steam.tags_url(app_id)
        self._get(url, lambda data: self._finish(genres + steam.find_types(data)))

    def _on_unknown_game(self) -> None:
        self._finish(())  # Steam non lo conosce: inutile chiederlo a ogni avvio

    def _on_error(self, reason: str) -> None:
        # Senza generi il gioco funziona lo stesso: si riprova al prossimo avvio.
        self._start_next()

    def _finish(self, genres: tuple[str, ...]) -> None:
        game = self._current
        self._start_next()
        self.found.emit(game, genres)
