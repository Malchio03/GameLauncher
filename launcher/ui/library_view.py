"""Vista a categorie: barra laterale a sinistra, copertine a destra."""

from collections.abc import Collection

from PySide6.QtCore import QPoint, QRect, QSignalBlocker, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QScrollArea,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

from launcher.i18n import tr
from launcher.models import Game
from launcher.ui.cover_grid import CoverGrid, Section

# Le voci della barra laterale. Le categorie hanno davanti CATEGORY, così una
# categoria chiamata "favorites" non si confonde con i preferiti.
ALL = "all"
FAVORITES = "favorites"
TO_FINISH = "to_finish"
TO_UPDATE = "to_update"
UNCATEGORIZED = "uncategorized"
CATEGORY = "category:"

KEY_ROLE = Qt.ItemDataRole.UserRole


class LibraryView(QWidget):
    launch_requested = Signal(object)  # gioco
    menu_requested = Signal(object, QPoint)  # gioco, posizione sullo schermo
    section_requested = Signal(str)  # chiave della sezione da aprire nel carosello

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._games: list[Game] = []
        self._to_update: set[str] = set()  # gli id dei giochi
        self._query = ""

        self.sidebar = QTreeWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(220)
        self.sidebar.setHeaderHidden(True)
        self.sidebar.setRootIsDecorated(False)
        self.sidebar.setColumnCount(2)  # nome e numero di giochi
        header = self.sidebar.header()
        header.setStretchLastSection(False)
        header.setMinimumSectionSize(20)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.sidebar.currentItemChanged.connect(self._refresh_grid)

        self.grid = CoverGrid()
        self.grid.launch_requested.connect(self.launch_requested)
        self.grid.menu_requested.connect(self.menu_requested)
        self.grid.section_requested.connect(self.section_requested)
        self.grid.current_moved.connect(self._scroll_to)
        self._scroll = QScrollArea()
        self._scroll.setObjectName("gridArea")
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidget(self.grid)
        self.setFocusProxy(self.grid)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.sidebar)
        layout.addWidget(self._scroll, stretch=1)

    def set_games(
        self, games: list[Game], query: str, to_update: Collection[str] = ()
    ) -> None:
        """La barra mostra tutta la libreria, la griglia solo ciò che si cerca."""
        self._games = sorted(games, key=lambda game: game.name.casefold())
        self._query = query
        self._to_update = set(to_update)
        self._refresh_sidebar()
        self._refresh_grid()

    def show_all(self) -> None:
        self.choose(ALL)

    def choose(self, key: str) -> None:
        for row in range(self.sidebar.topLevelItemCount()):
            item = self.sidebar.topLevelItem(row)
            if item.data(0, KEY_ROLE) == key:
                self.sidebar.setCurrentItem(item)
                return

    def select_game(self, game_id: str) -> None:
        self.grid.select_game(game_id)

    def chosen(self) -> str:
        item = self.sidebar.currentItem()
        return item.data(0, KEY_ROLE) if item else ALL

    def title_of(self, key: str) -> str:
        """Il nome di una voce della barra, nella lingua attuale."""
        for row in range(self.sidebar.topLevelItemCount()):
            item = self.sidebar.topLevelItem(row)
            if item.data(0, KEY_ROLE) == key:
                return item.text(0)
        return ""

    # --- barra laterale --------------------------------------------------

    def _refresh_sidebar(self) -> None:
        """Riscrive le voci, mantenendo quella scelta se esiste ancora."""
        chosen = self.chosen()
        with QSignalBlocker(self.sidebar):  # altrimenti ogni voce ridisegna la griglia
            self.sidebar.clear()
            self._add_heading(tr("Giochi"))
            self._add_entry(tr("Tutti i giochi"), ALL)
            self._add_entry(tr("Preferiti"), FAVORITES)
            self._add_entry(tr("Da finire"), TO_FINISH)
            if self._to_update:
                self._add_entry(tr("Da aggiornare"), TO_UPDATE)
            categories = self._categories()
            if categories:
                self._add_heading(tr("Categorie"))
                for key, name in categories.items():
                    self._add_entry(name, CATEGORY + key)
                if self.games_in(UNCATEGORIZED):
                    self._add_entry(tr("Senza categoria"), UNCATEGORIZED)
            self.show_all()
            self.choose(chosen)

    def _add_heading(self, text: str) -> None:
        item = QTreeWidgetItem(self.sidebar, [text.upper()])
        item.setFlags(Qt.ItemFlag.NoItemFlags)  # non si può scegliere
        item.setForeground(0, QColor("#6f6f6f"))

    def _add_entry(self, text: str, key: str) -> None:
        item = QTreeWidgetItem(self.sidebar, [text, str(len(self.games_in(key)))])
        item.setData(0, KEY_ROLE, key)
        item.setToolTip(0, text)
        item.setForeground(1, QColor("#8c8c8c"))
        item.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

    def _categories(self) -> dict[str, str]:
        """Le categorie in ordine: {"horror": "Horror"}, senza doppioni."""
        names: dict[str, str] = {}
        for game in self._games:
            for category in game.categories:
                names.setdefault(category.casefold(), category)
        return dict(sorted(names.items()))

    def games_in(self, key: str) -> list[Game]:
        """I giochi di una voce della barra, in ordine alfabetico."""
        if key == ALL:
            return self._games
        if key == FAVORITES:
            return [game for game in self._games if game.favorite]
        if key == TO_FINISH:
            return [game for game in self._games if game.to_finish]
        if key == TO_UPDATE:
            return [game for game in self._games if game.id in self._to_update]
        if key == UNCATEGORIZED:
            return [game for game in self._games if not game.categories]
        return [
            game
            for game in self._games
            if key in {CATEGORY + category.casefold() for category in game.categories}
        ]

    # --- griglia ---------------------------------------------------------

    def _refresh_grid(self) -> None:
        chosen = self.chosen()
        categories = self._categories()
        if chosen == ALL and categories:
            keys = [(tr("Da aggiornare"), TO_UPDATE), (tr("Da finire"), TO_FINISH)]
            keys += [(name, CATEGORY + key) for key, name in categories.items()]
            keys.append((tr("Senza categoria"), UNCATEGORIZED))
        else:
            item = self.sidebar.currentItem()
            keys = [(item.text(0) if item else "", chosen)]
        sections = [
            Section(key, title, [g for g in self.games_in(key) if self._query in g.name.casefold()])
            for title, key in keys
        ]
        self.grid.set_sections(sections, self._empty_message(chosen))

    def _empty_message(self, chosen: str) -> str:
        if not self._games:
            return tr("La libreria è vuota: premi «Importa giochi» o «Aggiungi gioco».")
        if chosen == FAVORITES and not self._query:
            return tr("Nessun preferito: aggiungine uno con il tasto destro.")
        if chosen == TO_FINISH and not self._query:
            return tr("Nessun gioco da finire: segnane uno con il tasto destro.")
        return tr("Nessun gioco corrisponde alla ricerca.")

    def _scroll_to(self, rect: QRect) -> None:
        # Un po' di margine, così si vedono anche il titolo della sezione e il nome.
        center = rect.center()
        self._scroll.ensureVisible(
            center.x(), center.y(), rect.width() // 2, rect.height() // 2 + 50
        )
