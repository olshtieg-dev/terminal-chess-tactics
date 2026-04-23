# Terminal Chess

Terminal Chess is a small, self-contained chess project built for the terminal.
It includes a playable chess menu, a simple built-in AI, a tactics trainer that
loads real puzzle data, and a CLI wrapper that is being shaped for packaging as
a Debian-style `.deb`.

The project is intentionally lightweight:
- no web frontend
- no database
- no framework layer
- just Python, a puzzle import helper, and a terminal UI

That makes it a good fit for iterative chess experimentation and for distro
packaging on Debian-based systems or any environment that still expects a `.deb`
artifact.

## What It Does

- `PvP` mode lets two humans play on the same terminal.
- `PvE` mode lets you play against a basic built-in AI.
- `Tactics` mode loads puzzle positions from `puzzles.csv` and walks through
  the solution line one move at a time.
- `import` builds a local puzzle file from the official Lichess puzzle dump.
- `config` stores a few saved preferences under your home directory.

## Local Setup

The cleanest way to run this locally is from a virtual environment. On WSL or
another Linux shell, use this flow:

```bash
cd ~/code/tactics-testing
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip setuptools wheel
python -m pip install -e .
```

That keeps the install local to the project and lets your code changes load
immediately.

## Basic Commands

Launch the main menu:

```bash
terminal-chess
```

Show the built-in command help:

```bash
terminal-chess -help
```

Start tactics mode directly:

```bash
terminal-chess tactics
```

Start tactics mode for a specific rating band:

```bash
terminal-chess tactics 1200
```

Load the full puzzle pool and ignore the saved target rating:

```bash
terminal-chess tactics all
```

Import puzzles from the Lichess dump:

```bash
terminal-chess import
```

## Config Commands

The app stores its preferences using the XDG defaults:

```bash
~/.config/terminal-chess/config.json
```

You can inspect or reset the saved defaults with:

```bash
terminal-chess config show
terminal-chess config reset
```

You can also update the stored tactics target or PvE depth:

```bash
terminal-chess config set tactics 1200
terminal-chess config set depth 4
```

The saved values remember:
- the last tactics target rating
- the last PvE depth choice

If `XDG_CONFIG_HOME` is set, the app will respect it.

## Puzzle Data

The tactics trainer expects a local `puzzles.csv` in the repo root.
That file is built from the official Lichess puzzle dump using
[`import_puzzles.py`](./import_puzzles.py).

The import flow is interactive by default:

```bash
terminal-chess import
```

If you are experimenting directly, you can also run the helper script on its own:

```bash
python import_puzzles.py
```

## State Files

User puzzle progress is stored outside the repo in app state:

```bash
~/.local/state/terminal-chess/user_stats.json
```

That file tracks solved puzzle IDs plus the tactics correct/wrong counters.
If `XDG_STATE_HOME` is set, the app will respect it.

## Debian Packaging Direction

The project already has:
- a `pyproject.toml`
- a `terminal-chess` console script entry point
- XDG-aware config and state paths

That keeps it close to a portable `.deb` package layout. The next step is to
wire up Debian packaging metadata and confirm the install works cleanly across
Linux systems that still use `.deb` packages.
