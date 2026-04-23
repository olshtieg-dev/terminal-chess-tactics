import sys
import subprocess
import json
from pathlib import Path

from chess import ChessGame
import import_puzzles


CONFIG_PATH = Path.home() / ".config" / "terminal-chess" / "config.json"


def save_config(config):
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
    except OSError:
        pass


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
    if command == "config":
        if len(args) > 1 and args[1] in ("set", "save"):
            if len(args) < 4:
                print("Usage: terminal-chess config set [tactics|depth] VALUE")
                return 1
            key = args[2]
            value = args[3]
            game = ChessGame()
            config = game.config
            if key in ("tactics", "target", "rating"):
                try:
                    config["last_tactics_target_rating"] = int(value)
                except ValueError:
                    print("Tactics target must be a whole number.")
                    return 1
            elif key in ("depth", "pve"):
                try:
                    config["last_pve_depth"] = max(1, int(value))
                except ValueError:
                    print("PvE depth must be a whole number.")
                    return 1
            else:
                print("Unknown config key. Use `tactics` or `depth`.")
                return 1
            save_config(config)
            print("Saved config updated.")
            return 0
        if len(args) > 1 and args[1] in ("show", "print", "view"):
            game = ChessGame()
            config = game.config
            print("Saved config:")
            print(f"  last_tactics_target_rating: {config.get('last_tactics_target_rating')}")
            print(f"  last_pve_depth: {config.get('last_pve_depth')}")
            print(f"  path: ~/.config/terminal-chess/config.json")
            return 0
        if len(args) > 1 and args[1] in ("reset", "clear", "wipe"):
            game = ChessGame()
            game.reset_saved_defaults()
            print("Saved config cleared.")
            return 0
        if len(args) > 1 and args[1] in ("-h", "--help", "help"):
            print("Usage: terminal-chess config [show|set|reset]")
            print("  terminal-chess config show")
            print("  terminal-chess config set tactics 1200")
            print("  terminal-chess config set depth 4")
            print("  terminal-chess config reset")
            print("Clears ~/.config/terminal-chess/config.json")
            return 0
        print("Usage: terminal-chess config [show|set|reset]")
        return 1

    if command == "tactics":
        if len(args) > 1 and args[1] in ("-h", "--help", "help"):
            print("Usage: terminal-chess tactics [target_rating]")
            print("Example: terminal-chess tactics 1200")
            print("This starts tactics mode in the target_rating +/- 100 band.")
            print("Use `terminal-chess tactics all` to ignore the saved target and load the full set.")
            return 0
        if len(args) > 1 and args[1] in ("all", "--all"):
            ChessGame().play_tactics(force_all=True)
            return 0
        target_rating = None
        if len(args) > 1:
            try:
                target_rating = int(args[1])
            except ValueError:
                print("Optional tactics rating must be a whole number, like `terminal-chess tactics 1200`.")
                return 1
        ChessGame().play_tactics(target_rating=target_rating)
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
        print("  terminal-chess config show   Show saved defaults")
        print("  terminal-chess config set tactics 1200")
        print("  terminal-chess config set depth 4")
        print("  terminal-chess config reset  Clear saved defaults")
        print("  terminal-chess tactics    Jump straight to tactics mode")
        print("  terminal-chess tactics 1200  Start tactics in the 1100-1300 band")
        print("  terminal-chess tactics all    Start tactics with no rating filter")
        print("  terminal-chess import     Build puzzles.csv from the Lichess dump")
        return 0

    print(f"Unknown command: {command}")
    print("Run `terminal-chess --help` for usage.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
