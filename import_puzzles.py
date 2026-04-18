"""
Download and filter the official Lichess puzzle database into a local CSV
that the tactics trainer can load directly.
**Run this and adjust values to your liking**
python import_puzzles.py --download --min-rating 800 --max-rating 1400 --limit 500


Defaults:
- rating range: 800 to 1400
- output limit: 500 puzzles

That 500-puzzle cap is intentional for quick local testing and smaller files.
Raise --limit if you want a larger training set, or remove/adjust it later once
you know how much disk space and startup time you want to spend.
"""

import argparse
import csv
import io
import os
import urllib.request

PUZZLE_URL = "https://database.lichess.org/lichess_db_puzzle.csv.zst"


def iter_csv_rows_from_zst(zst_path):
    try:
        import zstandard as zstd
    except ImportError as exc:
        raise SystemExit(
            "Missing dependency: zstandard. Install it with `pip install zstandard` and try again."
        ) from exc

    with open(zst_path, "rb") as f:
        dctx = zstd.ZstdDecompressor()
        with dctx.stream_reader(f) as reader:
            text_stream = io.TextIOWrapper(reader, encoding="utf-8", newline="")
            yield from csv.DictReader(text_stream)


def download_file(url, out_path):
    with urllib.request.urlopen(url) as response, open(out_path, "wb") as out:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)


def to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def main():
    parser = argparse.ArgumentParser(description="Download and filter Lichess puzzle CSV data.")
    parser.add_argument("--min-rating", type=int, default=800)
    parser.add_argument("--max-rating", type=int, default=1400)
    parser.add_argument("--limit", type=int, default=500, help="Max puzzles to write.")
    parser.add_argument("--download", action="store_true", help="Download the official zst file first.")
    parser.add_argument("--source", default="lichess_db_puzzle.csv.zst", help="Path to a local .zst file.")
    parser.add_argument("--output", default="puzzles.csv", help="Output CSV path.")
    args = parser.parse_args()

    source_path = args.source
    if args.download:
        print(f"Downloading {PUZZLE_URL} ...")
        download_file(PUZZLE_URL, source_path)

    if not os.path.exists(source_path):
        raise SystemExit(
            f"Source file not found: {source_path}\n"
            f"Use --download to fetch it from {PUZZLE_URL}"
        )

    selected = []
    for row in iter_csv_rows_from_zst(source_path):
        rating = to_int(row.get("Rating"))
        if rating is None or not (args.min_rating <= rating <= args.max_rating):
            continue
        selected.append(row)
        if len(selected) >= args.limit:
            break

    if not selected:
        raise SystemExit("No puzzles matched the requested rating range.")

    fieldnames = [
        "PuzzleId",
        "FEN",
        "Moves",
        "Rating",
        "RatingDeviation",
        "Popularity",
        "NbPlays",
        "Themes",
        "GameUrl",
        "OpeningTags",
    ]

    with open(args.output, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in selected:
            writer.writerow({k: row.get(k, "") for k in fieldnames})

    print(f"Wrote {len(selected)} puzzles to {args.output}")


if __name__ == "__main__":
    main()
