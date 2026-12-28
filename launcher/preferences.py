"""Le scelte dell'utente, salvate in settings.ini."""

from dataclasses import asdict, dataclass, fields

from PySide6.QtCore import QSettings

from launcher.i18n import AUTOMATIC, LANGUAGES

# I valori ammessi per ogni scelta: il primo è quello iniziale.
CHOICES = {
    "language": (AUTOMATIC, *LANGUAGES),
    "theme": ("night", "blue", "graphite", "teal", "purple", "sunset"),
    "accent": ("white", "blue", "green", "purple", "orange", "red"),
    "stars": ("many", "few", "none"),
    "intro": ("full", "short", "off"),
    "sounds": ("on", "off"),
}


@dataclass(frozen=True)
class Preferences:
    language: str = CHOICES["language"][0]
    theme: str = CHOICES["theme"][0]
    accent: str = CHOICES["accent"][0]
    stars: str = CHOICES["stars"][0]
    intro: str = CHOICES["intro"][0]
    sounds: str = CHOICES["sounds"][0]


def load_preferences(settings: QSettings) -> Preferences:
    """Un valore mancante o sconosciuto torna a quello iniziale."""
    saved = {field.name: settings.value(field.name) for field in fields(Preferences)}
    return Preferences(
        **{name: value for name, value in saved.items() if value in CHOICES[name]}
    )


def save_preferences(settings: QSettings, preferences: Preferences) -> bool:
    for name, value in asdict(preferences).items():
        settings.setValue(name, value)
    settings.sync()  # scrive subito, così un errore si scopre ora
    return settings.status() == QSettings.Status.NoError
