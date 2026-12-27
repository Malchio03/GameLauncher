"""Scarica le copertine in sottofondo, senza bloccare l'interfaccia."""

from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage

from launcher import steam
from launcher.i18n import tr
from launcher.ui.steam_fetcher import SteamFetcher


class CoverFetcher(SteamFetcher):
    found = Signal(object, str)  # gioco, percorso della copertina
    failed = Signal(object, str)  # gioco, motivo

    def __init__(self, covers_dir: Path, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.covers_dir = covers_dir

    def _on_app_id(self, app_id: int) -> None:
        self._get(steam.details_url(app_id), lambda data: self._on_details(app_id, data))

    def _on_unknown_game(self) -> None:
        self._fail(tr("Copertina non trovata: controlla il nome o scegli un'immagine"))

    def _on_error(self, reason: str) -> None:
        self._fail(tr("Copertina non scaricata: {error}", error=reason))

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
        try:
            self.covers_dir.mkdir(parents=True, exist_ok=True)      # crea la cartella delle copertine se non esiste già
            path.write_bytes(data)
        except OSError as error:
            self._fail(tr("Copertina non salvata: {error}", error=error))
            return
        game = self._current
        self._start_next()
        self.found.emit(game, str(path))

    def _fail(self, reason: str) -> None:
        game = self._current
        self._start_next()
        self.failed.emit(game, reason)
