from PySide6.QtCore import QSettings

from launcher.preferences import Preferences, load_preferences, save_preferences


def settings_file(tmp_path):
    return QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)


def test_choices_are_read_back(tmp_path):
    chosen = Preferences(language="it", theme="teal", accent="red", stars="none", intro="short", sounds="off")
    assert load_preferences(settings_file(tmp_path)) == Preferences()
    assert save_preferences(settings_file(tmp_path), chosen)
    assert load_preferences(settings_file(tmp_path)) == chosen


def test_unknown_values_go_back_to_the_first_choice(tmp_path):
    settings = settings_file(tmp_path)
    settings.setValue("language", "en")
    settings.setValue("accent", "fucsia")
    settings.setValue("stars", ["many", "few"])  # nel file: stars=many, few
    assert load_preferences(settings) == Preferences(language="en")
