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


def test_categories_are_cleaned_and_favorite_is_kept():
    game = Game(name="Zelda", executable="z", categories=("Avventura",), favorite=True)
    dialog = GameDialog(game=game)
    assert dialog.categories_edit.text() == "Avventura"

    dialog.categories_edit.setText(" Horror, coop,, horror ,")

    assert dialog.game().categories == ("Horror", "coop")
    assert dialog.game().favorite


def test_to_finish_is_kept_or_can_be_written_as_a_category():
    dialog = GameDialog(game=Game(name="Zelda", executable="z", to_finish=True))
    assert dialog.categories_edit.text() == ""
    assert dialog.game().to_finish

    dialog = GameDialog(game=ZELDA)
    dialog.categories_edit.setText("Horror, da finire")
    assert dialog.game().categories == ("Horror",)
    assert dialog.game().to_finish
