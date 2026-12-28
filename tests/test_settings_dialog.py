from launcher.preferences import CHOICES, Preferences
from launcher.ui.settings_dialog import SettingsDialog
from launcher.ui.theme import ACCENTS, THEMES

BOXES = {
    "language": "language_box",
    "accent": "accent_box",
    "stars": "stars_box",
    "intro": "intro_box",
}


def test_dialog_starts_from_the_saved_choices():
    chosen = Preferences(language="en", theme="blue", accent="green", stars="few", intro="off")
    assert SettingsDialog(None, chosen).preferences() == chosen


def test_dialog_offers_every_choice():
    dialog = SettingsDialog(None, Preferences())
    assert dialog.theme_picker.choices() == CHOICES["theme"]
    for name, box_name in BOXES.items():
        box = getattr(dialog, box_name)
        assert tuple(box.itemData(i) for i in range(box.count())) == CHOICES[name]
    assert set(THEMES) == set(CHOICES["theme"])
    assert set(ACCENTS) == set(CHOICES["accent"])


def test_only_one_theme_can_be_chosen():
    dialog = SettingsDialog(None, Preferences())
    dialog.theme_picker.choose("sunset")
    assert dialog.preferences().theme == "sunset"
    assert sum(button.isChecked() for button in dialog.theme_picker._buttons.values()) == 1
