"""La scheda di un gioco: copertina, ore di gioco e azioni."""

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractButton,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from launcher.i18n import locale, tr
from launcher.models import Game
from launcher.playtime import Playtime
from launcher.stores import store_name
from launcher.ui.covers import cover_pixmap
from launcher.ui.toggle import Toggle

COVER = QSize(260, 390)


class DetailsView(QWidget):
    launch_requested = Signal(object)  # gioco
    stop_requested = Signal(object)  # gioco
    favorite_requested = Signal(object)  # gioco
    to_finish_requested = Signal(object)  # gioco
    update_requested = Signal()
    edit_requested = Signal(object)  # gioco
    uninstall_requested = Signal(object)  # gioco

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._game: Game | None = None
        self._playtime: Playtime | None = None
        self._message = ""
        self._playing = False

        self.cover = QLabel()
        self.cover.setFixedSize(COVER)
        self.name = _label("gameName")
        self.tags = _label("gameTags")
        self.hours = _label("gameHours")
        self.last_played = _label("gameValue")
        self.source = _label("gameValue")

        self.update_button = QPushButton()
        self.update_button.clicked.connect(self.update_requested)
        self.to_finish = Toggle()
        self.to_finish.clicked.connect(self._ask_to_finish)

        self.play_button = QPushButton()
        self.play_button.setObjectName("play")
        self.play_button.clicked.connect(self._play_or_stop)
        self.favorite_button = QPushButton()
        self.favorite_button.clicked.connect(
            lambda: self.favorite_requested.emit(self._game)
        )
        self.edit_button = QPushButton()
        self.edit_button.clicked.connect(lambda: self.edit_requested.emit(self._game))
        self.uninstall_button = QPushButton()
        self.uninstall_button.setObjectName("danger")
        self.uninstall_button.clicked.connect(
            lambda: self.uninstall_requested.emit(self._game)
        )
        self.setFocusProxy(self.play_button)

        self._facts = QFormLayout()
        self._facts.setHorizontalSpacing(24)
        self._facts.setVerticalSpacing(10)
        # I testi usano tutta la larghezza e vanno a capo; il pulsante resta com'è.
        self._facts.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )
        self.update_button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        for value in (
            self.hours,
            self.last_played,
            self.source,
            self.update_button,
            self.to_finish,
        ):
            self._facts.addRow(QLabel(), value)

        # Senza un valore proprio erediterebbero lo spazio largo della vista.
        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        for button in (
            self.play_button,
            self.favorite_button,
            self.edit_button,
            self.uninstall_button,  # in fondo: lontano da Avvia, per non premerlo per sbaglio
        ):
            buttons.addWidget(button)
        buttons.addStretch()

        text = QVBoxLayout()
        text.setSpacing(6)
        text.addStretch()
        text.addWidget(self.name)
        text.addWidget(self.tags)
        text.addSpacing(20)
        text.addLayout(self._facts)
        text.addSpacing(24)
        text.addLayout(buttons)
        text.addStretch()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(40)
        layout.addStretch(1)
        layout.addWidget(self.cover)
        layout.addLayout(text, stretch=4)

    def game(self) -> Game | None:
        return self._game

    def set_playtime(self, playtime: Playtime | None, message: str = "") -> None:
        """Senza ore si legge il messaggio, che spiega perché mancano."""
        self._playtime = playtime
        self._message = message

    def set_game(
        self, game: Game, needs_update: bool = False, playing: bool = False
    ) -> None:
        """Riscrive la scheda, anche quando cambia la lingua."""
        if self._game is None or (game.name, game.cover) != (self._game.name, self._game.cover):
            self._show_cover(game)
        self._game = game
        self._playing = playing

        self.name.setText(game.name)
        tags = [tr("Preferito")] if game.favorite else []
        self.tags.setText("  ·  ".join([*tags, *game.categories]))
        self.tags.setVisible(bool(self.tags.text()))

        from_steam = store_name(game.executable) == "Steam"
        for value, title in (
            (self.hours, tr("Ore totali") if from_steam else tr("Ore misurate")),
            (self.last_played, tr("Ultima partita")),
            (self.source, tr("Si avvia da")),
            (self.update_button, tr("Aggiornamento")),
            (self.to_finish, tr("Da finire")),
        ):
            self._facts.labelForField(value).setText(title)
        self.hours.setText(self._hours_text())
        last = self._playtime.last_played if self._playtime else None
        self._facts.setRowVisible(self.last_played, last is not None)
        if last:
            self.last_played.setText(
                locale().toString(last.date(), locale().FormatType.LongFormat)
            )
        self.source.setText(store_name(game.executable) or game.executable)

        self.update_button.setText(tr("Apri i download di Steam"))
        if not needs_update and self.focusWidget() is self.update_button:
            self.play_button.setFocus()  # sta per sparire: la tastiera non deve perdersi
        self._facts.setRowVisible(self.update_button, needs_update)
        self.to_finish.setChecked(game.to_finish)
        self.to_finish.setAccessibleName(tr("Da finire"))

        self.play_button.setText(tr("Ferma") if playing else tr("Avvia"))
        self.favorite_button.setText(
            tr("Togli dai preferiti") if game.favorite else tr("Aggiungi ai preferiti")
        )
        self.edit_button.setText(tr("Modifica…"))
        self.uninstall_button.setText(tr("Disinstalla"))

    def _play_or_stop(self) -> None:
        signal = self.stop_requested if self._playing else self.launch_requested
        signal.emit(self._game)

    def _ask_to_finish(self) -> None:
        self.to_finish_requested.emit(self._game)
        # Il clic l'ha già spostato: se il salvataggio non riesce, torna indietro.
        self.to_finish.setChecked(self._game.to_finish)

    def _show_cover(self, game: Game) -> None:
        ratio = self.devicePixelRatioF()
        image = cover_pixmap(game).scaled(
            COVER * ratio,
            Qt.AspectRatioMode.IgnoreAspectRatio,  # le proporzioni sono già 2:3
            Qt.TransformationMode.SmoothTransformation,
        )
        image.setDevicePixelRatio(ratio)
        self.cover.setPixmap(image)

    def _hours_text(self) -> str:
        if self._playtime is None:
            return self._message
        if not self._playtime.minutes and self._playtime.last_played:
            return tr("Meno di un minuto")
        return format_minutes(self._playtime.minutes)

    def keyPressEvent(self, event) -> None:
        # Fuori dalle finestre di dialogo Qt preme i pulsanti solo con Spazio.
        button = self.focusWidget()
        is_enter = event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
        if is_enter and isinstance(button, QAbstractButton):
            if not event.isAutoRepeat():
                button.click()
        else:
            super().keyPressEvent(event)


def format_minutes(minutes: int) -> str:
    """Da 2550 a "42 h 30 min"."""
    if not minutes:
        return tr("Mai giocato")
    hours, rest = divmod(minutes, 60)
    parts = [f"{hours} h"] if hours else []
    if rest:
        parts.append(f"{rest} min")
    return " ".join(parts)


def _label(name: str) -> QLabel:
    label = QLabel()
    label.setObjectName(name)
    label.setTextFormat(Qt.TextFormat.PlainText)  # un nome come "<b>" resta com'è
    label.setWordWrap(True)
    return label
