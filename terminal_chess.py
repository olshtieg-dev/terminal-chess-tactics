import sys
import subprocess

from chess import ChessGame
import import_puzzles


def ensure_zstandard():
    try:
        import zstandard  # noqa: F401
        return True
    except ImportError:
        print("The import command needs the `zstandard` package to read the Lichess .zst dump.")
        answer = input("Install it now with pip? [Y/n]: ").strip().lower()
        if answer in ("", "y", "yes"):
            cmd = [sys.executable, "-m", "pip", "install", "zstandard"]
            try:
                subprocess.check_call(cmd)
            except subprocess.CalledProcessError:
                print("Install failed. Please install `zstandard` manually and try again.")
                return False
            return True
        print("Import cancelled.")
        return False


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)

    if not args or args[0] in ("play", "game"):
        ChessGame().play()
        return 0

    command = args[0]
    if command == "tactics":
        ChessGame().play_tactics()
        return 0

    if command == "import":
        if not ensure_zstandard():
            return 1
        import_puzzles.main(args[1:])
        return 0

    if command in ("help", "-h", "--help"):
        print("terminal-chess commands:")
        print("  terminal-chess            Launch the chess menu")
        print("  terminal-chess play       Launch the chess menu")
        print("  terminal-chess tactics    Jump straight to tactics mode")
        print("  terminal-chess import     Build puzzles.csv from the Lichess dump")
        return 0

    print(f"Unknown command: {command}")
    print("Run `terminal-chess --help` for usage.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
