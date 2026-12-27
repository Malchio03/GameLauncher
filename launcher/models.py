"""Il modello dei dati: che cos'è un gioco per questo programma."""

from collections.abc import Iterable
from dataclasses import asdict, dataclass, field, replace
from uuid import uuid4

from launcher.i18n import tr

# "Da finire" scritto a mano, in tutte le lingue dell'interfaccia.
TO_FINISH_NAMES = {"da finire", "to finish"}


def unique_categories(categories: Iterable[str]) -> tuple[str, ...]:
    """Toglie vuoti e doppioni: di "Horror" e "horror" resta il primo."""
    unique: dict[str, str] = {}
    for category in map(str.strip, categories):
        if category:
            unique.setdefault(category.casefold(), category)
    return tuple(unique.values())


@dataclass(frozen=True)
class Game:
    """Un gioco della libreria.

    È immutabile (frozen): per modificarlo se ne crea una copia con
    dataclasses.replace(), così nessuno può cambiarlo senza salvarlo.
    """

    name: str
    executable: str
    cover: str | None = None
    categories: tuple[str, ...] = ()
    favorite: bool = False
    to_finish: bool = False
    # I generi di Steam si aggiungono una volta sola: se ne togli uno, non ritorna.
    genres_added: bool = False
    # Lo stesso per i tipi, come "Sparatutto", che si cercano dalla versione 1.6.0.
    types_added: bool = False
    id: str = field(default_factory=lambda: uuid4().hex)

    def __post_init__(self) -> None:
        for label, value in (
            ("name", self.name),
            ("executable", self.executable),
            ("id", self.id),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(tr("il campo '{label}' deve essere un testo non vuoto", label=label))
        if self.cover is not None and not isinstance(self.cover, str):
            raise ValueError(tr("il campo 'cover' deve essere un testo o nullo"))
        if not isinstance(self.categories, tuple) or not all(
            isinstance(category, str) and category.strip() for category in self.categories
        ):
            raise ValueError(tr("il campo 'categories' deve essere un elenco di testi"))
        if not isinstance(self.favorite, bool):
            raise ValueError(tr("il campo 'favorite' deve essere vero o falso"))
        if not isinstance(self.to_finish, bool):
            raise ValueError(tr("il campo 'to_finish' deve essere vero o falso"))
        if not isinstance(self.genres_added, bool):
            raise ValueError(tr("il campo 'genres_added' deve essere vero o falso"))
        if not isinstance(self.types_added, bool):
            raise ValueError(tr("il campo 'types_added' deve essere vero o falso"))

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Game":
        categories = data.get("categories", [])  # assente nelle librerie più vecchie
        if isinstance(categories, list):  # il formato JSON non ha le tuple
            categories = tuple(categories)
        game = cls(
            id=data["id"],
            name=data["name"],
            executable=data["executable"],
            cover=data.get("cover"),
            categories=categories,
            favorite=data.get("favorite", False),
            to_finish=data.get("to_finish", False),
            genres_added=data.get("genres_added", False),
            types_added=data.get("types_added", False),
        )
        return written_to_finish(game)


def written_to_finish(game: Game) -> Game:
    """Se "Da finire" è scritto tra le categorie, accende l'interruttore.

    Prima si poteva segnare solo così: altrimenti ci sarebbero due sezioni uguali.
    """
    others = tuple(c for c in game.categories if c.casefold() not in TO_FINISH_NAMES)
    if others == game.categories:
        return game
    return replace(game, categories=others, to_finish=True)
