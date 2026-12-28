"""Crea i suoni dell'interfaccia: python tools/make_sounds.py

Serve solo a chi vuole cambiarli: il risultato è già nel repository.
"""

import math
import struct
import wave
from pathlib import Path

FOLDER = Path(__file__).parent.parent / "launcher" / "assets" / "sounds"
RATE = 44100  # campioni al secondo
ATTACK_S = 0.004  # partire da zero evita un "clic"

# Ogni nota: quando comincia, quanto dura (secondi), frequenza (Hz), volume (0-1).
SOUNDS = {
    "move": [(0, 0.05, 660, 0.10)],
    "open": [(0, 0.12, 523, 0.12), (0.05, 0.18, 784, 0.12)],
    "back": [(0, 0.12, 784, 0.10), (0.05, 0.18, 523, 0.12)],
    "launch": [(0, 0.5, 523, 0.11), (0.08, 0.5, 659, 0.11), (0.16, 0.6, 784, 0.13)],
}


def samples(notes: list[tuple[float, float, float, float]]) -> list[float]:
    length = max(start + duration for start, duration, _, _ in notes)
    mixed = [0.0] * round(length * RATE)
    for start, duration, frequency, volume in notes:
        first = round(start * RATE)
        for i in range(round(duration * RATE)):
            if first + i >= len(mixed):
                break
            t = i / RATE
            # Sale in fretta e poi si spegne fino a zero, come una corda pizzicata.
            envelope = min(1, t / ATTACK_S) * (1 - t / duration) ** 3
            mixed[first + i] += volume * envelope * math.sin(2 * math.pi * frequency * t)
    return mixed


def write(path: Path, values: list[float]) -> None:
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)  # 16 bit
        file.setframerate(RATE)
        file.writeframes(struct.pack(f"<{len(values)}h", *(round(v * 32767) for v in values)))


if __name__ == "__main__":
    FOLDER.mkdir(exist_ok=True)
    for name, notes in SOUNDS.items():
        write(FOLDER / f"{name}.wav", samples(notes))
