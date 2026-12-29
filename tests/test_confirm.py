import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from launcher.i18n import set_language
from launcher.ui.confirm import confirm
from launcher.ui.theme import DANGER, WINDOWS_STYLE


def ask(respond, **options):
    """Apre la domanda e risponde con respond(finestra, pulsanti)."""
    parent = QWidget()
    parent.setStyleSheet(WINDOWS_STYLE)

    def later():
        box = QApplication.activeModalWidget()
        try:
            respond(box, {button.text(): button for button in box.buttons()})
        finally:
            box.close()  # se respond fallisce, il test non deve restare in attesa

    QTimer.singleShot(0, later)
    return confirm(parent, "Titolo", "Fermare <b>Doom</b>?\n\nDettagli.", "Ferma", **options)


def test_only_the_action_button_confirms():
    assert ask(lambda box, buttons: buttons["Ferma"].click())
    assert not ask(lambda box, buttons: buttons["Annulla"].click())


def test_the_action_is_red():
    colors = {}

    def look(box, buttons):
        for text, button in buttons.items():
            colors[text] = button.palette().buttonText().color().name()

    ask(look)
    assert colors == {"Ferma": DANGER, "Annulla": "#ffffff"}


@pytest.mark.parametrize("key", [Qt.Key.Key_Return, Qt.Key.Key_Escape])
def test_enter_and_escape_refuse(key):
    assert not ask(lambda box, buttons: QTest.keyClick(box, key))


@pytest.mark.parametrize("language, cancel", [("it", "Annulla"), ("en", "Cancel")])
def test_texts_and_buttons(language, cancel):
    set_language(language)
    seen = []
    ask(lambda box, buttons: seen.append((box.text(), box.informativeText(), set(buttons))))
    assert seen == [("Fermare <b>Doom</b>?", "Dettagli.", {"Ferma", cancel})]


def test_the_refusing_button_can_say_something_else():
    seen = []
    ask(lambda box, buttons: seen.extend(buttons), cancel="Tieni")
    assert set(seen) == {"Ferma", "Tieni"}
