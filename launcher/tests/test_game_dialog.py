from PySide6.QtWidgets import QDialogButtonBox

from launcher.models import Game
from launcher.ui.game_dialog import GameDialog

ZELDA = Game(name="Zelda", executable="zelda.exe")


def test_dialog_requires_name_and_file_and_keeps_the_id():
    dialog = GameDialog(game=ZELDA)
    save = dialog.buttons.button(QDialogButtonBox.StandardButton.Save)
    assert save.isEnabled()

    dialog.name_edit.setText("   ")
    assert not save.isEnabled()

    dialog.name_edit.setText(" Zelda II ")
    assert dialog.game() == Game(id=ZELDA.id, name="Zelda II", executable="zelda.exe")
