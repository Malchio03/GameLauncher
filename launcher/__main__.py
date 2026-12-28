"""Punto di ingresso: python -m launcher"""

import sys
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from launcher.i18n import set_language, tr
from launcher.playtime import PlaytimeStore
from launcher.preferences import load_preferences
from launcher.storage import LibraryError
from launcher.stores import steam_updates
from launcher.ui.cover_fetcher import CoverFetcher
from launcher.ui.fonts import install_fonts
from launcher.ui.genre_fetcher import GenreFetcher
from launcher.ui.icons import APP_ICON
from launcher.ui.main_window import MainWindow
from launcher.ui.play_tracker import PlayTracker
from launcher.ui.sounds import Sounds


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("game-launcher")
    app.setWindowIcon(QIcon(str(APP_ICON)))
    install_fonts(app)

    data_dir = Path(
        QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    )
    settings = QSettings(str(data_dir / "settings.ini"), QSettings.Format.IniFormat)
    set_language(load_preferences(settings).language)
    try:
        window = MainWindow(
            data_dir / "library.json",
            CoverFetcher(data_dir / "covers"),
            settings,
            genre_fetcher=GenreFetcher(),
            tracker=PlayTracker(PlaytimeStore(data_dir / "playtime.json")),
            find_updates=steam_updates,
            play_sound=Sounds().play,
        )
    except LibraryError as error:
        # Meglio fermarsi che aprire una libreria vuota e sovrascrivere il file.
        QMessageBox.critical(None, tr("Libreria non leggibile"), str(error))
        return 1

    window.show()
    window.play_intro()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
