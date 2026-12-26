from PySide6.QtGui import QColor, QPixmap

from launcher.models import Game
from launcher.ui.covers import COVER_SIZE, cover_pixmap


def test_covers_always_have_the_same_size(tmp_path):
    image = QPixmap(800, 300)
    image.fill(QColor("red"))
    path = tmp_path / "cover.png"
    assert image.save(str(path))

    for cover in (None, str(path), str(tmp_path / "sparita.png")):
        game = Game(name="Doom", executable="doom.exe", cover=cover)
        assert cover_pixmap(game).size() == COVER_SIZE
