from PySide6.QtCore import Qt

from launcher.models import Game
from launcher.ui.import_dialog import ImportDialog


def test_only_checked_games_are_chosen():
    portal = Game(name="Portal 2", executable="steam://rungameid/620")
    hades = Game(name="hades", executable="com.epicgames.launcher://apps/x")
    dialog = ImportDialog(None, [portal, hades])
    assert dialog.chosen() == [hades, portal]  # in ordine alfabetico
    assert "Epic Games" in dialog.list.item(0).text()

    dialog.list.item(0).setCheckState(Qt.CheckState.Unchecked)
    assert dialog.chosen() == [portal]
    assert "(1)" in dialog.import_button.text()

    dialog.list.item(1).setCheckState(Qt.CheckState.Unchecked)
    assert not dialog.import_button.isEnabled()
