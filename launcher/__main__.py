"""Punto di ingresso: python -m launcher"""

import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QApplication, QMessageBox

from launcher.storage import LibraryError
from launcher.ui.cover_fetcher import CoverFetcher
from launcher.ui.fonts import install_fonts
from launcher.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("game-launcher")
    install_fonts(app)

    data_dir = Path(
        QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    )
    try:
        window = MainWindow(data_dir / "library.json", CoverFetcher(data_dir / "covers"))
    except LibraryError as error:
        # Meglio fermarsi che aprire una libreria vuota e sovrascrivere il file.
        QMessageBox.critical(None, "Libreria non leggibile", str(error))
        return 1

    window.show()
    window.play_intro()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
