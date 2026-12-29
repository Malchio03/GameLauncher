"""Le lingue dell'interfaccia.

I testi nel codice sono in italiano e passano da tr(), che li traduce.
Per aggiungere un testo: usarlo con tr("…") e scriverne qui la traduzione.
"""

from PySide6.QtCore import QLocale

AUTOMATIC = "auto"
LANGUAGES = {"it": "Italiano", "en": "English"}  # ognuna scritta nella propria lingua

_ENGLISH = {
    # finestra principale
    "I miei giochi": "My games",
    "Cerca un gioco…": "Search games…",
    "Importa giochi": "Import games",
    "Cerca i giochi installati con Steam ed Epic Games": "Find games installed with Steam and Epic Games",
    "Aggiungi gioco": "Add game",
    "Impostazioni": "Settings",
    "Nessun gioco corrisponde alla ricerca.": "No games match your search.",
    "La libreria è vuota: premi «Importa giochi» o «Aggiungi gioco».": "Your library is empty: press “Import games” or “Add game”.",
    "Nessun preferito: aggiungine uno con il tasto destro.": "No favorites yet: add one with a right click.",
    "Scorri": "Browse",
    "Opzioni": "Options",
    "Invio": "Enter",
    "Tasto destro": "Right click",
    "Scheda": "Details",
    "Scheda del gioco": "Game details",
    "Scegli": "Select",
    "Torna indietro": "Go back",
    "Ore totali": "Total time",
    "Ultima partita": "Last played",
    "Si avvia da": "Starts from",
    "Mai giocato": "Never played",
    "Steam non le ha ancora salvate": "Not saved by Steam yet",
    "Ore misurate": "Measured time",
    "Meno di un minuto": "Less than a minute",
    "Si contano quando lo avvii da qui": "Counted when you start it from here",
    "Non si possono misurare per questo file": "Cannot be measured for this file",
    "Impossibile leggere le ore di Steam: {error}": "Could not read the playtime from Steam: {error}",
    "parentesi non corrispondenti": "mismatched braces",
    "Torna al carosello": "Back to carousel",
    "Torna alle categorie": "Back to categories",
    "Torna a tutti i giochi": "Back to all games",
    "Giochi": "Games",
    "Senza categoria": "Uncategorized",
    "Tutti i giochi": "All games",
    "Preferiti": "Favorites",
    "Preferito": "Favorite",
    "Aggiungi ai preferiti": "Add to favorites",
    "Togli dai preferiti": "Remove from favorites",
    "Da finire": "To finish",
    "Da aggiornare": "Needs update",
    "Aggiornamento": "Update",
    "Apri i download di Steam": "Open Steam downloads",
    "Apri i download di Steam: giochi da aggiornare {count}": "Open Steam downloads: games to update {count}",
    "Impossibile aprire Steam": "Could not open Steam",
    "Segna come da finire": "Mark as to finish",
    "Togli da «Da finire»": "Remove from “To finish”",
    "Nessun gioco da finire: segnane uno con il tasto destro.": "Nothing to finish: mark a game with a right click.",
    "Avvia": "Play",
    "Ferma": "Stop",
    "Ferma il gioco": "Stop the game",
    "Fermare {name}?\nI progressi non salvati potrebbero andare persi.": "Stop {name}?\nUnsaved progress may be lost.",
    "{name} è ancora aperto. Chiuderlo lo stesso?\nI progressi non salvati andranno persi.\n\nProgrammi: {programs}": "{name} is still open. Close it anyway?\nUnsaved progress will be lost.\n\nPrograms: {programs}",
    "Forza la chiusura": "Force close",
    "Impossibile fermare {name}": "Could not stop {name}",
    "Modifica…": "Edit…",
    "Rimuovi dalla libreria…": "Remove from library…",
    "Disinstalla il gioco": "Uninstall the game",
    "Disinstalla": "Uninstall",
    "Disinstalla…": "Uninstall…",
    "Sei sicuro di voler disinstallare «{name}»?": "Are you sure you want to uninstall “{name}”?",
    "Steam ti chiederà conferma, poi cancellerà i file del gioco.": "Steam will ask you to confirm, then delete the game's files.",
    "Si aprirà la libreria di Epic Games: lì premi i tre puntini del gioco e scegli «Disinstalla».": "Your Epic Games library will open: click the game's three dots there and choose “Uninstall”.",
    "Si aprirà l'elenco delle app di Windows: cerca il gioco e scegli «Disinstalla».\nSe non c'è, non ha un programma di disinstallazione e i suoi file vanno eliminati a mano.": "The Windows list of apps will open: find the game and choose “Uninstall”.\nIf it is not there, it has no uninstaller and its files must be deleted by hand.",
    "Prima chiudi il gioco, poi potrai disinstallarlo.": "Close the game first, then you can uninstall it.",
    "Impossibile disinstallare {name}": "Could not uninstall {name}",
    "«{name}» non risulta installato.\nVuoi toglierlo anche dalla libreria?": "“{name}” does not appear to be installed.\nRemove it from your library too?",
    "Impossibile avviare {name}": "Could not start {name}",
    "Rimuovi gioco": "Remove game",
    "Rimuovi": "Remove",
    "Tieni in libreria": "Keep in library",
    "Rimuovere «{name}» dalla libreria?\nI file del gioco non vengono toccati.": "Remove “{name}” from your library?\nThe game's files are not touched.",
    "Salvataggio non riuscito": "Could not save",
    # importazione
    "File non leggibili: {names}": "Unreadable files: {names}",
    "I giochi di Steam ed Epic Games sono già tutti in libreria.": "All your Steam and Epic Games games are already in your library.",
    "Non ho trovato giochi installati con Steam o Epic Games.": "No games installed with Steam or Epic Games were found.",
    "Togli la spunta ai giochi che non vuoi in libreria.": "Uncheck the games you don't want in your library.",
    "Importa ({count})": "Import ({count})",
    # aggiunta e modifica
    "Modifica gioco": "Edit game",
    "File del gioco": "Game file",
    "Nome": "Name",
    "Copertina": "Cover",
    "Vuota: la cerca da solo in base al nome": "Empty: found automatically from the name",
    "Categorie": "Categories",
    "Separate da virgole: Horror, Cooperativo": "Separated by commas: Horror, Co-op",
    "Sfoglia…": "Browse…",
    "Salva": "Save",
    "Annulla": "Cancel",
    "Scegli il gioco": "Choose the game",
    "Scegli la copertina": "Choose the cover",
    "Giochi (*.exe *.lnk *.bat *.url *.app);;Tutti i file (*)": "Games (*.exe *.lnk *.bat *.url *.app);;All files (*)",
    "Immagini (*.png *.jpg *.jpeg *.webp *.bmp)": "Images (*.png *.jpg *.jpeg *.webp *.bmp)",
    # impostazioni
    "Lingua": "Language",
    "Come il sistema": "Same as system",
    "Tema": "Theme",
    "Nero stellato": "Starry black",
    "Blu notte": "Midnight blue",
    "Grafite": "Graphite",
    "Petrolio": "Teal",
    "Ametista": "Amethyst",
    "Tramonto": "Sunset",
    "Colore": "Color",
    "Bianco": "White",
    "Blu": "Blue",
    "Verde": "Green",
    "Viola": "Purple",
    "Arancione": "Orange",
    "Rosso": "Red",
    "Stelle": "Stars",
    "Tante": "Many",
    "Poche": "Few",
    "Nessuna": "None",
    "Animazione iniziale": "Opening animation",
    "Completa": "Full",
    "Breve": "Short",
    "Spenta": "Off",
    "Suoni": "Sounds",
    "Accesi": "On",
    "Spenti": "Off",
    "Impossibile salvare le impostazioni in {path}": "Could not save the settings to {path}",
    # copertine
    "Ricerca della copertina…": "Looking for the cover…",
    "controlla la connessione": "check your connection",
    "Copertina non scaricata: {error}": "Cover not downloaded: {error}",
    "Copertina non salvata: {error}": "Cover not saved: {error}",
    "Copertina non trovata: controlla il nome o scegli un'immagine": "Cover not found: check the name or choose an image",
    "Steam non ha una copertina per questo gioco": "Steam has no cover for this game",
    "Copertina non scaricata: immagine non valida": "Cover not downloaded: invalid image",
    "risposta di Steam non riconosciuta": "unrecognized response from Steam",
    # tipi di gioco
    "Sparatutto": "Shooter",
    "Horror": "Horror",
    "Platform": "Platformer",
    "Rompicapo": "Puzzle",
    "Picchiaduro": "Fighting",
    # file e avvio
    "File non trovato: {path}": "File not found: {path}",
    "Libreria non leggibile": "Unreadable library",
    "Impossibile leggere {path}: {error}": "Could not read {path}: {error}",
    "versione non supportata: {version}": "unsupported version: {version}",
    "Il file {path} non è una libreria valida: {error}": "{path} is not a valid library: {error}",
    "Impossibile salvare {path}: {error}": "Could not save {path}: {error}",
    "il campo '{label}' deve essere un testo non vuoto": "the '{label}' field must be non-empty text",
    "il campo 'cover' deve essere un testo o nullo": "the 'cover' field must be text or null",
    "il campo 'categories' deve essere un elenco di testi": "the 'categories' field must be a list of texts",
    "il campo 'genres_added' deve essere vero o falso": "the 'genres_added' field must be true or false",
    "il campo 'to_finish' deve essere vero o falso": "the 'to_finish' field must be true or false",
    "il campo 'types_added' deve essere vero o falso": "the 'types_added' field must be true or false",
    "il campo 'favorite' deve essere vero o falso": "the 'favorite' field must be true or false",
}

_language = "it"


def tr(text: str, **values: object) -> str:
    """Traduce il testo e poi riempie i segnaposto, come {name}."""
    if _language == "en":
        text = _ENGLISH.get(text, text)
    return text.format(**values)


def set_language(choice: str) -> None:
    """Accetta "it", "en" o AUTOMATIC, che segue la lingua del sistema."""
    global _language
    _language = choice if choice in LANGUAGES else _system_language()


def current_language() -> str:
    return _language


def locale() -> QLocale:
    """Per scrivere le date nella lingua scelta."""
    return QLocale(_language)


def _system_language() -> str:
    preferred = QLocale.system().uiLanguages()
    return "it" if preferred and preferred[0].lower().startswith("it") else "en"
