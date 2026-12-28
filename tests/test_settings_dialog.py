from launcher.preferences import CHOICES, Preferences
from launcher.ui.settings_dialog import SettingsDialog
from launcher.ui.theme import ACCENTS

BOXES = {
    "language": "language_box",
    "accent": "accent_box",
    "stars": "stars_box",
    "intro": "intro_box",
}


def test_dialog_starts_from_the_saved_choices():
    chosen = Preferences(language="en", accent="green", stars="few", intro="off")
    assert SettingsDialog(None, chosen).preferences() == chosen


def test_dialog_offers_every_choice():
    dialog = SettingsDialog(None, Preferences())
    for name, values in CHOICES.items():
        box = getattr(dialog, BOXES[name])
        assert tuple(box.itemData(i) for i in range(box.count())) == values
    assert set(ACCENTS) == set(CHOICES["accent"])
