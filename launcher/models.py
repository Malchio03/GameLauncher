"""Il modello dei dati: che cos'è un gioco per questo programma."""

from dataclasses import asdict, dataclass, field
from uuid import uuid4

from launcher.i18n import tr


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

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Game":
        categories = data.get("categories", [])  # assente nelle librerie più vecchie
        if isinstance(categories, list):  # il formato JSON non ha le tuple
            categories = tuple(categories)
        return cls(
            id=data["id"],
            name=data["name"],
            executable=data["executable"],
            cover=data.get("cover"),
            categories=categories,
            favorite=data.get("favorite", False),
        )
