# Tactics Testing

A small sandbox repo for experimenting with chess tactics ideas, puzzles, and testing workflows.

## Goal

This repo will be used to play around with the next step of the project before folding anything back into the main chess codebase.

## Status

- Scaffold only
- Ready for experiments

## Pre-Packaging Install

If you are running from source in WSL or another Linux shell, use a virtual
environment before packaging or installing the project:

```bash
cd /mnt/c/Users/otism/code/tactics-testing
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip setuptools wheel
python -m pip install .
```

After that, launch the app with:

```bash
terminal-chess
```

If you are still iterating on the source tree, you can also run the module
directly from the activated environment:

```bash
python -m terminal_chess
```

## Running

If the project is installed or packaged, the main command is:

```bash
terminal-chess
```

That launches the interactive chess menu.
If you choose PvE from the menu, you will also be prompted for a difficulty
level that changes the AI search depth.

You can also jump straight into tactics training:

```bash
terminal-chess tactics
```

To start in a specific band, pass a target rating:

```bash
terminal-chess tactics 1200
```

That loads puzzles in the 1100-1300 range.

If you want the full puzzle pool regardless of the saved target rating:

```bash
terminal-chess tactics all
```

## Importing Puzzles

The tactics trainer uses the official Lichess puzzle CSV format. The helper script
[`import_puzzles.py`](/c:/Users/otism/code/tactics-testing/import_puzzles.py) can download
the puzzle dump, filter it around a target rating, and write a local [`puzzles.csv`](/c:/Users/otism/code/tactics-testing/puzzles.csv)
that the game reads directly.

The default import flow is interactive:

```bash
terminal-chess import
```

It will prompt for:
- a target rating
- a puzzle count limit, defaulting to 500

The importer automatically filters to target rating +/- 100.
You can also nudge the target up or down in 100-point steps when prompted.

If you want to run it directly, the same script works on its own too:

```bash
python import_puzzles.py
```

If you want a non-interactive import, you can still pass flags like `--target-rating`
and `--limit` manually. You can also nudge the target in 100-point steps without
prompts:

```bash
terminal-chess import --target-rating 1200 --adjust 100 --limit 500
terminal-chess import --target-rating 1200 --adjust -100 --limit 500
```

## Packaging Note

This repo now includes a `pyproject.toml` and a `terminal-chess` console script entry
point, so packagers can install the project and expose the `terminal-chess` command
from their distro package.

## Dependencies

Runtime dependency:
- `zstandard` for reading the official Lichess `.zst` puzzle dump during import

Install the project with:

```bash
pip install .
```

That will pull in the declared dependency list from `pyproject.toml`.

For WSL or other externally managed Python installs, prefer the virtual
environment flow above instead of installing system-wide.

## Config

The app stores a small JSON config at:

```bash
~/.config/terminal-chess/config.json
```

It remembers:
- the last tactics target rating
- the last PvE depth choice

Delete that file if you want to reset the saved defaults, or use the CLI:

```bash
terminal-chess config reset
terminal-chess config show
terminal-chess config set tactics 1200
terminal-chess config set depth 4
```

Yes, on Linux and WSL this lives under the current user's home directory at
`~/.config/terminal-chess/config.json`.
