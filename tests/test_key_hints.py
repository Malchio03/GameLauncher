from launcher.ui.key_hints import Hint, Key, KeyHints


def test_every_key_has_a_different_drawing():
    drawings = []
    for key in Key:
        hints = KeyHints()
        hints.set_hints([Hint((key,), "Prova")])
        hints.resize(hints.sizeHint())
        drawings.append(hints.grab().toImage())
    for i, drawing in enumerate(drawings):
        assert drawing not in drawings[i + 1 :]


def test_screen_readers_get_the_text():
    hints = KeyHints()
    hints.set_hints([Hint((Key.ENTER,), "Avvia"), Hint((Key.ESCAPE,), "Indietro")])
    assert hints.accessibleName() == "Invio: Avvia, Esc: Indietro"
