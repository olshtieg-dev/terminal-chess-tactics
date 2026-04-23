"""
Download and filter the official Lichess puzzle database into a local CSV
that the tactics trainer can load directly.

Recommended interactive flow:
  python import_puzzles.py

That will prompt for a target rating, filter the puzzle dump to target +/- 100,
and use a default output limit of 500 puzzles unless you choose otherwise.

The 500-puzzle cap is intentional for quick local testing and smaller files.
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


def prompt_int(prompt, default=None):
    suffix = f" [{default}]" if default is not None else ""
    while True:
        raw = input(f"{prompt}{suffix}: ").strip()
        if not raw:
            return default
        try:
            return int(raw)
        except ValueError:
            print("Please enter a whole number.")


def prompt_yes_no(prompt, default=True):
    suffix = " [Y/n]" if default else " [y/N]"
    while True:
        raw = input(f"{prompt}{suffix}: ").strip().lower()
        if not raw:
            return default
        if raw in ("y", "yes"):
            return True
        if raw in ("n", "no"):
            return False
        print("Please answer yes or no.")


def prompt_rating_offset(target_rating):
    while True:
        raw = input("Adjust target rating: [+100, -100, or Enter to keep]: ").strip().lower()
        if not raw:
            return target_rating
        if raw in ("+100", "100", "up", "higher", "h"):
            return target_rating + 100
        if raw in ("-100", "down", "lower", "l"):
            return target_rating - 100
        print("Please enter +100, -100, or press Enter to keep the current target.")


def apply_rating_adjustment(target_rating, adjustment):
    if adjustment is None:
        return target_rating
    if adjustment not in (-100, 0, 100):
        raise ValueError("adjustment must be one of -100, 0, or 100")
    return target_rating + adjustment


def main(argv=None):
    parser = argparse.ArgumentParser(description="Download and filter Lichess puzzle CSV data.")
    parser.add_argument("--target-rating", type=int, default=None, help="Target rating to filter around.")
    parser.add_argument("--min-rating", type=int, default=None, help="Lower bound when not using --target-rating.")
    parser.add_argument("--max-rating", type=int, default=None, help="Upper bound when not using --target-rating.")
    parser.add_argument("--limit", type=int, default=None, help="Max puzzles to write.")
    parser.add_argument(
        "--adjust",
        type=int,
        choices=(-100, 0, 100),
        default=None,
        help="Adjust --target-rating by 100-point steps without prompting.",
    )
    parser.add_argument("--download", action="store_true", help="Download the official zst file first.")
    parser.add_argument("--source", default="lichess_db_puzzle.csv.zst", help="Path to a local .zst file.")
    parser.add_argument("--output", default="puzzles.csv", help="Output CSV path.")
    args = parser.parse_args(argv)

    if args.target_rating is None and (args.min_rating is None or args.max_rating is None):
        target = prompt_int("Target rating", 1200)
        args.target_rating = target

    if args.target_rating is not None:
        args.target_rating = apply_rating_adjustment(args.target_rating, args.adjust)

    if args.target_rating is not None and args.adjust is None:
        args.target_rating = prompt_rating_offset(args.target_rating)

    if args.target_rating is not None:
        min_rating = args.target_rating - 100
        max_rating = args.target_rating + 100
    else:
        min_rating = args.min_rating
        max_rating = args.max_rating

    if min_rating is None:
        min_rating = prompt_int("Minimum rating", 800)
    if max_rating is None:
        max_rating = prompt_int("Maximum rating", 1400)

    if args.limit is None:
        args.limit = prompt_int("How many puzzles should we write", 500)

    source_path = args.source
    if args.download or not os.path.exists(source_path):
        if not args.download and not os.path.exists(source_path):
            if not prompt_yes_no(f"Source file not found at {source_path}. Download the official dump now?", True):
                raise SystemExit("Import cancelled.")
        print(f"Downloading {PUZZLE_URL} ...")
        download_file(PUZZLE_URL, source_path)

    selected = []
    for row in iter_csv_rows_from_zst(source_path):
        rating = to_int(row.get("Rating"))
        if rating is None or not (min_rating <= rating <= max_rating):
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
