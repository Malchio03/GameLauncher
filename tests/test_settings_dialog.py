import pytest

from launcher.ui.settings_dialog import SettingsDialog


@pytest.mark.parametrize(
    ("saved", "shown"), [("en", "en"), ("it", "it"), ("auto", "auto"), ("xx", "auto")]
)
def test_dialog_starts_from_the_saved_language(saved, shown):
    assert SettingsDialog(None, saved).language() == shown
