# Game Launcher

**[Italiano](#italiano)** · **[English](#english)**

![Il carosello dei giochi / The game carousel](docs/screenshot.png)

<!-- GIF: salvala come docs/demo.gif, poi elimina questa riga e la riga di chiusura qui sotto.
![Demo](docs/demo.gif)
-->

---

## Italiano

Un launcher semplice, in stile console, che raccoglie tutti i giochi del PC in un unico posto.

### Perché esiste

Avevo il desktop pieno di `.exe` e i giochi divisi tra Steam ed Epic Games. Per giocare dovevo prima ricordarmi dove fosse ogni gioco. Con Game Launcher apro un solo programma, scorro le copertine e gioco.

<!-- PRIMA E DOPO: salva docs/prima.png e docs/dopo.png, poi elimina questa riga e la riga di chiusura qui sotto.
| Prima | Dopo |
|---|---|
| ![La cartella GAMES](docs/prima.png) | ![Game Launcher](docs/dopo.png) |
-->

### Funzioni

- Carosello di copertine in prospettiva, con riflessi e stelle che fluttuano
- Copertine cercate da sole in base al nome, oppure scelte da te
- Ricerca, modifica e rimozione dei giochi (i file del gioco non vengono mai toccati)
- Animazione iniziale con un pianeta di stelle
- Nessun account: la libreria resta sul tuo computer

![Animazione iniziale](docs/intro.png)

### Stato del progetto

È sviluppato su macOS e pensato per Windows. A ogni modifica del codice, GitHub esegue i test su Windows e crea l'`.exe`. La prova con giochi veri su un PC Windows è ancora da fare.

### Installazione

**Windows, senza installare Python**

1. Accedi a GitHub e apri l'ultima esecuzione riuscita nella [pagina delle build](https://github.com/Malchio03/GameLauncher/actions/workflows/windows.yml).
2. In fondo, sotto *Artifacts*, scarica `GameLauncher-windows`.
3. Estrai **tutta** la cartella e apri `GameLauncher.exe`, che ha bisogno dei file accanto.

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

I giochi si aggiungono a mano: premi **Aggiungi gioco**, scegli il file e controlla il nome, che serve a trovare la copertina.

- **Giochi sparsi:** scegli il loro `.exe`.
- **Steam ed Epic Games:** crea dal loro launcher il collegamento sul desktop e scegli quello. L'importazione automatica non c'è ancora.

### Comandi

| Comando | Azione |
|---|---|
| ← → o rotella | Scorri i giochi |
| Invio o doppio clic | Avvia |
| Tasto destro | Avvia, modifica, rimuovi |
| Ctrl+F (Cmd+F su Mac) | Cerca |
| F11 (Ctrl+Cmd+F su Mac) | Schermo intero |
| Un tasto o un clic | Salta l'animazione iniziale |

### Dati e privacy

La libreria e le copertine scaricate stanno in `%APPDATA%\game-launcher\` su Windows e in `~/Library/Application Support/game-launcher/` su macOS.

Per trovare le copertine, il **nome** dei giochi che non ne hanno una viene inviato alla ricerca pubblica di Steam. Percorsi e altri dati non vengono inviati.

### Sviluppo

Installa `requirements-dev.txt` al posto di `requirements.txt`, poi esegui i test:

```bash
.venv/bin/python -m pytest
```

| File | Compito |
|---|---|
| `models.py` | che cos'è un gioco |
| `storage.py` | salvataggio della libreria |
| `platforms.py` | avvio dei giochi, diverso per ogni sistema |
| `steam.py` | scelta della copertina giusta |
| `ui/` | finestra, carosello, animazioni |

Ho creato questo progetto per imparare, con l'aiuto di Claude Opus 5.6.

---

## English

A simple, console-style launcher that keeps all your PC games in one place.

### Why

My desktop was full of `.exe` files, and my games were split between Steam and Epic Games. Before playing, I had to remember where each game was. With Game Launcher I open one program, browse the covers and play.

<!-- BEFORE AND AFTER: save docs/prima.png and docs/dopo.png, then delete this line and the closing line below.
| Before | After |
|---|---|
| ![The GAMES folder](docs/prima.png) | ![Game Launcher](docs/dopo.png) |
-->

### Features

- Cover carousel in perspective, with reflections and floating stars
- Covers found automatically from the game's name, or chosen by you
- Search, edit and remove games (the game's own files are never touched)
- Opening animation with a planet made of stars
- No account: your library stays on your computer

The interface is in Italian only for now.

### Project status

It is developed on macOS and designed for Windows. On every code change, GitHub runs the tests on Windows and builds the `.exe`. It still has to be tried with real games on a Windows PC.

### Installation

**Windows, without installing Python**

1. Sign in to GitHub and open the latest successful run on the [builds page](https://github.com/Malchio03/GameLauncher/actions/workflows/windows.yml).
2. At the bottom, under *Artifacts*, download `GameLauncher-windows`.
3. Extract the **whole** folder and open `GameLauncher.exe`, which needs the files next to it.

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

Games are added by hand: press **Aggiungi gioco** (Add game), choose the file and check the name, which is used to find the cover.

- **Standalone games:** choose their `.exe`.
- **Steam and Epic Games:** create a desktop shortcut from their launcher and choose that. There is no automatic import yet.

### Controls

| Control | Action |
|---|---|
| ← → or mouse wheel | Browse games |
| Enter or double click | Launch |
| Right click | Launch, edit, remove |
| Ctrl+F (Cmd+F on Mac) | Search |
| F11 (Ctrl+Cmd+F on Mac) | Full screen |
| Any key or click | Skip the opening animation |

### Data and privacy

Your library and the downloaded covers are stored in `%APPDATA%\game-launcher\` on Windows and in `~/Library/Application Support/game-launcher/` on macOS.

To find covers, the **name** of each game without one is sent to Steam's public search. Paths and other data are not sent.

### Development

Install `requirements-dev.txt` instead of `requirements.txt`, then run the tests:

```bash
.venv/bin/python -m pytest
```

| File | Role |
|---|---|
| `models.py` | what a game is |
| `storage.py` | saving the library |
| `platforms.py` | launching games, different on each system |
| `steam.py` | choosing the right cover |
| `ui/` | window, carousel, animations |

I made this project to learn, with the help of Claude Opus 5.6.

---

## Licenza / License

[MIT](LICENSE). PySide6 (Qt): LGPL. Font [Geist](https://github.com/vercel/geist-font): [SIL Open Font License 1.1](launcher/assets/fonts/OFL.txt).

Le copertine appartengono ai rispettivi proprietari e non sono incluse in questo repository. Progetto non affiliato a Valve, Epic Games o Sony.

Covers belong to their respective owners and are not included in this repository. Not affiliated with Valve, Epic Games or Sony.
