<img src="docs/icon.png" width="96" alt="">

# Game Launcher

**[Italiano](#italiano)** · **[English](#english)**

![Demo: animazione iniziale, carosello, scheda, categorie e temi / opening animation, carousel, details, categories and themes](docs/demo.gif)

---

## Italiano

Un launcher semplice, in stile console, che raccoglie tutti i giochi del PC in un unico posto.

### Perché esiste

Avevo il desktop pieno di `.exe` e i giochi divisi tra Steam ed Epic Games. Per giocare dovevo prima ricordarmi dove fosse ogni gioco. Con Game Launcher apro un solo programma, scorro le copertine e gioco.

| Prima | Dopo |
|---|---|
| ![La cartella con i collegamenti ai giochi](docs/prima.jpg) | ![Game Launcher](docs/dopo.jpg) |

### Funzioni

- Carosello di copertine in prospettiva, con riflessi e stelle che fluttuano
- Copertine cercate da sole in base al nome, oppure scelte da te
- **Scheda del gioco** con le ore totali e l'ultima partita: quelle di Steam, o misurate dal launcher per Epic e `.exe`, e un pulsante per fermare il gioco
- Vista **Categorie**, con i giochi divisi per genere (preso da Steam), le tue categorie, i preferiti, i giochi da finire e quelli Steam da aggiornare
- Ricerca, modifica e rimozione dei giochi (i file del gioco non vengono mai toccati)
- **Disinstallazione** con il cestino rosso, o dalla scheda del gioco: la fa Steam, Epic Games o Windows, e il launcher non cancella mai file
- Animazione iniziale con un pianeta di stelle
- Interfaccia in italiano e in inglese: segue la lingua del sistema, oppure la scegli in **Impostazioni**
- **Sei temi**, più colore dei pulsanti, quantità di stelle e durata dell'animazione iniziale, in **Impostazioni**
- Suoni brevi quando scorri, apri una vista o avvii un gioco: si spengono in **Impostazioni**
- Nessun account: la libreria resta sul tuo computer

| Categorie | Scheda del gioco |
|---|---|
| ![Vista Categorie](docs/categorie.jpg) | ![Scheda del gioco con le ore](docs/scheda.jpg) |

**I temi:** Nero stellato, Blu notte, Grafite, Petrolio, Ametista e Tramonto.

![I sei temi](docs/temi.jpg)

### Stato del progetto

È sviluppato su macOS e pensato per Windows. A ogni modifica del codice, GitHub esegue i test su Windows e crea l'`.exe`. È stato provato su un PC Windows con una libreria di giochi veri.

### Installazione

**Windows, senza installare Python**

1. Scarica [GameLauncher-windows.zip](https://github.com/Malchio03/GameLauncher/releases/latest/download/GameLauncher-windows.zip).
2. Estrai **tutta** la cartella e apri `GameLauncher.exe`, che ha bisogno dei file accanto.

L'`.exe` non ha una firma digitale: se Windows mostra un avviso, scegli *Ulteriori informazioni → Esegui comunque*.

**Dal codice sorgente**

Serve [Python](https://www.python.org/downloads/) 3.11 o successivo.

Windows:

```powershell
git clone https://github.com/Malchio03/GameLauncher.git
cd GameLauncher
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m launcher
```

macOS:

```bash
git clone https://github.com/Malchio03/GameLauncher.git
cd GameLauncher
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m launcher
```

### Aggiungere i giochi

- **Steam ed Epic Games:** premi **Importa giochi** e scegli quali aggiungere tra quelli installati. I giochi già in libreria non vengono riproposti.
- **Giochi sparsi:** premi **Aggiungi gioco**, scegli il loro `.exe` e controlla il nome, che serve a trovare la copertina.

### Comandi

| Comando | Azione |
|---|---|
| ← → o rotella | Scorri i giochi |
| Invio o doppio clic | Avvia |
| I, o l'icona «i» in basso | Apri la scheda del gioco |
| Icona con la freccia in basso | Apri i download di Steam: un punto avvisa se ci sono giochi da aggiornare |
| Cestino rosso in basso | Disinstalla il gioco, dopo una conferma |
| Tasto destro | Avvia, scheda, preferiti, da finire, modifica, disinstalla, rimuovi |
| Clic sul titolo di una categoria | Scorri solo i suoi giochi |
| Esc | Torna indietro |
| Ctrl+F (Cmd+F su Mac) | Cerca |
| F11 (Ctrl+Cmd+F su Mac) | Schermo intero |
| Un tasto o un clic | Salta l'animazione iniziale |

### Dati e privacy

La libreria, le impostazioni e le copertine scaricate stanno in `%APPDATA%\game-launcher\` su Windows e in `~/Library/Application Support/game-launcher/` su macOS.

Per trovare copertine e generi, il **nome** dei giochi (o il loro codice Steam, se importati) viene inviato a Steam, una volta per gioco. Percorsi e altri dati non vengono inviati.

### Sviluppo

**Tecnologie:** Python 3.11, [PySide6](https://doc.qt.io/qtforpython-6/) (Qt 6) per interfaccia, disegno e rete, pytest per i test, PyInstaller e GitHub Actions per creare l'`.exe`.

Installa `requirements-dev.txt` al posto di `requirements.txt`, poi esegui i test:

```bash
.venv/bin/python -m pytest
```

| File | Compito |
|---|---|
| `models.py` | che cos'è un gioco |
| `storage.py` | salvataggio della libreria |
| `platforms.py` | avvio e chiusura dei giochi, diversi per ogni sistema |
| `steam.py` | scelta della copertina giusta e dei generi |
| `stores.py` | giochi installati con Steam ed Epic, e quelli da aggiornare |
| `playtime.py`, `tracking.py` | ore di gioco |
| `preferences.py` | scelte fatte nelle Impostazioni |
| `i18n.py` | traduzioni dell'interfaccia |
| `tools/` | creazione dell'icona e dei suoni |
| `ui/` | finestra, carosello, categorie, temi, animazioni, suoni |

Ho creato questo progetto per imparare, con l'aiuto di Claude Opus 5.6.

---

## English

A simple, console-style launcher that keeps all your PC games in one place.

### Why

My desktop was full of `.exe` files, and my games were split between Steam and Epic Games. Before playing, I had to remember where each game was. With Game Launcher I open one program, browse the covers and play.

| Before | After |
|---|---|
| ![The folder of game shortcuts](docs/prima.jpg) | ![Game Launcher](docs/dopo.jpg) |

### Features

- Cover carousel in perspective, with reflections and floating stars
- Covers found automatically from the game's name, or chosen by you
- **Game details** with total time and last session: Steam's own, or measured by the launcher for Epic and `.exe` games, and a button to stop the game
- **Categories** view, with your games grouped by genre (from Steam), your own categories, favorites, games to finish and Steam games that need an update
- Search, edit and remove games (the game's own files are never touched)
- **Uninstall** with the red trash can, or from the game details: Steam, Epic Games or Windows does it, and the launcher never deletes files
- Opening animation with a planet made of stars
- **Six themes**, plus button color, number of stars and length of the opening animation, in **Settings**
- Short sounds when you browse, open a view or launch a game: turn them off in **Settings**
- No account: your library stays on your computer

The interface is available in English and Italian.

| Categories | Game details |
|---|---|
| ![Categories view](docs/categorie.jpg) | ![Game details with total time](docs/scheda.jpg) |

**Themes:** Starry black, Midnight blue, Graphite, Teal, Amethyst and Sunset.

![The six themes](docs/temi.jpg)

### Project status

It is developed on macOS and designed for Windows. On every code change, GitHub runs the tests on Windows and builds the `.exe`. It has been tried on a Windows PC with a library of real games.

### Installation

**Windows, without installing Python**

1. Download [GameLauncher-windows.zip](https://github.com/Malchio03/GameLauncher/releases/latest/download/GameLauncher-windows.zip).
2. Extract the **whole** folder and open `GameLauncher.exe`, which needs the files next to it.

The `.exe` is not digitally signed: if Windows shows a warning, choose *More info → Run anyway*.

**From source**

You need [Python](https://www.python.org/downloads/) 3.11 or later.

Windows:

```powershell
git clone https://github.com/Malchio03/GameLauncher.git
cd GameLauncher
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m launcher
```

macOS:

```bash
git clone https://github.com/Malchio03/GameLauncher.git
cd GameLauncher
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m launcher
```

### Adding games

- **Steam and Epic Games:** press **Import games** and pick which installed games to add. Games already in your library are not offered again.
- **Standalone games:** press **Add game**, choose their `.exe` and check the name, which is used to find the cover.

### Controls

| Control | Action |
|---|---|
| ← → or mouse wheel | Browse games |
| Enter or double click | Launch |
| I, or the “i” icon at the bottom | Open the game details |
| Arrow icon at the bottom | Open Steam downloads: a dot tells you when games need an update |
| Red trash can at the bottom | Uninstall the game, after a confirmation |
| Right click | Launch, details, favorites, to finish, edit, uninstall, remove |
| Click a category's title | Browse only its games |
| Esc | Go back |
| Ctrl+F (Cmd+F on Mac) | Search |
| F11 (Ctrl+Cmd+F on Mac) | Full screen |
| Any key or click | Skip the opening animation |

### Data and privacy

Your library, settings and downloaded covers are stored in `%APPDATA%\game-launcher\` on Windows and in `~/Library/Application Support/game-launcher/` on macOS.

To find covers and genres, the **name** of each game (or its Steam ID, if imported) is sent to Steam, once per game. Paths and other data are not sent.

### Development

**Built with:** Python 3.11, [PySide6](https://doc.qt.io/qtforpython-6/) (Qt 6) for interface, drawing and networking, pytest for the tests, PyInstaller and GitHub Actions to build the `.exe`.

Install `requirements-dev.txt` instead of `requirements.txt`, then run the tests:

```bash
.venv/bin/python -m pytest
```

| File | Role |
|---|---|
| `models.py` | what a game is |
| `storage.py` | saving the library |
| `platforms.py` | launching and closing games, different on each system |
| `steam.py` | choosing the right cover and genres |
| `stores.py` | games installed with Steam and Epic, and those to update |
| `playtime.py`, `tracking.py` | time played |
| `preferences.py` | choices made in Settings |
| `i18n.py` | interface translations |
| `tools/` | creating the icon and the sounds |
| `ui/` | window, carousel, categories, themes, animations, sounds |

I made this project to learn, with the help of Claude Opus 5.6.

---

## Licenza / License

[MIT](LICENSE). PySide6 (Qt): LGPL. Font [Geist](https://github.com/vercel/geist-font): [SIL Open Font License 1.1](launcher/assets/fonts/OFL.txt).

Le copertine appartengono ai rispettivi proprietari: compaiono solo nelle immagini dimostrative e non sono distribuite con il programma. Progetto non affiliato a Valve, Epic Games o Sony.

Covers belong to their respective owners: they appear only in the demo images and are not distributed with the program. Not affiliated with Valve, Epic Games or Sony.
