import sys
import wave

import pytest

from launcher.ui.sounds import BACK, FOLDER, LAUNCH, MOVE, NAMES, OPEN, Sounds, play_file


@pytest.mark.parametrize("name", NAMES)
def test_every_sound_is_a_short_and_quiet_file(name):
    with wave.open(str(FOLDER / f"{name}.wav")) as file:
        assert file.getsampwidth() == 2
        assert file.getnframes() / file.getframerate() < 1
        data = memoryview(file.readframes(file.getnframes())).cast("h")
    assert 1000 < max(map(abs, data)) < 32767 / 2
    assert abs(data[0]) < 50 and abs(data[-1]) < 50  # niente "clic" agli estremi


def test_moves_are_not_played_too_close_together():
    played, now = [], [0.0]
    sounds = Sounds(play=lambda path: played.append(path.stem), clock=lambda: now[0])
    for seconds, name in [(0, MOVE), (0.03, MOVE), (0.1, MOVE), (0.11, OPEN), (0.13, MOVE), (0.14, BACK)]:
        now[0] = seconds
        sounds.play(name)
    assert played == [MOVE, MOVE, OPEN, BACK]


@pytest.mark.parametrize("error", [OSError, RuntimeError])
def test_a_computer_without_audio_is_not_a_problem(error):
    def fail(path):
        raise error

    Sounds(play=fail).play(LAUNCH)


@pytest.mark.skipif(sys.platform != "win32", reason="winsound esiste solo su Windows")
def test_windows_accepts_the_sound_files():
    try:
        play_file(FOLDER / "move.wav")
    except RuntimeError:
        pytest.skip("questo computer non ha una scheda audio")
