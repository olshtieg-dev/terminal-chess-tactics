# Tactics Testing

A small sandbox repo for experimenting with chess tactics ideas, puzzles, and testing workflows.

## Goal

This repo will be used to play around with the next step of the project before folding anything back into the main chess codebase.

## Status

- Scaffold only
- Ready for experiments

## Puzzle Import

The tactics trainer uses the official Lichess puzzle CSV format. The helper script
[`import_puzzles.py`](/c:/Users/otism/code/tactics-testing/import_puzzles.py) can download
the puzzle dump, filter it by rating, and write a local [`puzzles.csv`](/c:/Users/otism/code/tactics-testing/puzzles.csv)
that the game reads directly.

By default the importer:
- filters puzzles to the 800-1400 rating band
- writes 500 puzzles for quick local testing

Use `--limit` to raise that cap when you want a larger set.
