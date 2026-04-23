import os
import csv
import json
import sys
import random
from pathlib import Path

from app_paths import config_path, user_stats_path

PIECES = {
    'white': {'P': '♙', 'R': '♖', 'N': '♘', 'B': '♗', 'Q': '♕', 'K': '♔'},
    'black': {'p': '♟', 'r': '♜', 'n': '♞', 'b': '♝', 'q': '♛', 'k': '♚'}
}

W_SQUARE, B_SQUARE, RESET = "\033[48;5;252m\033[38;5;232m", "\033[48;5;238m\033[38;5;255m", "\033[0m"
WHITE_PIECE, BLACK_PIECE = "\033[38;5;46m", "\033[38;5;196m"
CONFIG_PATH = config_path()
USER_STATS_PATH = user_stats_path()
LEGACY_USER_STATS_PATH = Path("user_stats.json")

# --- Piece-Square Tables (White perspective, flip for Black) ---
PST = {
    'P': [ [0,  0,  0,  0,  0,  0,  0,  0], [50, 50, 50, 50, 50, 50, 50, 50], [10, 10, 20, 30, 30, 20, 10, 10], [5,  5, 10, 25, 25, 10,  5,  5], [0,  0,  0, 20, 20,  0,  0,  0], [5, -5,-10,  0,  0,-10, -5,  5], [5, 10, 10,-20,-20, 10, 10,  5], [0,  0,  0,  0,  0,  0,  0,  0]],
    'N': [[-50,-40,-30,-30,-30,-30,-40,-50], [-40,-20,  0,  0,  0,  0,-20,-40], [-30,  0, 10, 15, 15, 10,  0,-30], [-30,  5, 15, 20, 20, 15,  5,-30], [-30,  0, 15, 20, 20, 15,  0,-30], [-30,  5, 10, 15, 15, 10,  5,-30], [-40,-20,  0,  5,  5,  0,-20,-40], [-50,-40,-30,-30,-30,-30,-40,-50]],
    'B': [[-20,-10,-10,-10,-10,-10,-10,-20], [-10,  0,  0,  0,  0,  0,  0,-10], [-10,  0,  5, 10, 10,  5,  0,-10], [-10,  5,  5, 10, 10,  5,  5,-10], [-10,  0, 10, 10, 10, 10,  0,-10], [-10, 10, 10, 10, 10, 10, 10,-10], [-10,  5,  0,  0,  0,  0,  5,-10], [-20,-10,-10,-10,-10,-10,-10,-20]],
    'R': [[ 0,  0,  0,  0,  0,  0,  0,  0], [ 5, 10, 10, 10, 10, 10, 10,  5], [-5,  0,  0,  0,  0,  0,  0, -5], [-5,  0,  0,  0,  0,  0,  0, -5], [-5,  0,  0,  0,  0,  0,  0, -5], [-5,  0,  0,  0,  0,  0,  0, -5], [-5,  0,  0,  0,  0,  0,  0, -5], [ 0,  0,  0,  5,  5,  0,  0,  0]],
    'Q': [[-20,-10,-10, -5, -5,-10,-10,-20], [-10,  0,  0,  0,  0,  0,  0,-10], [-10,  0,  5,  5,  5,  5,  0,-10], [ -5,  0,  5,  5,  5,  5,  0, -5], [  0,  0,  5,  5,  5,  5,  0, -5], [-10,  5,  5,  5,  5,  5,  0,-10], [-10,  0,  5,  0,  0,  0,  0,-10], [-20,-10,-10, -5, -5,-10,-10,-20]],
    'K': [[-30,-40,-40,-50,-50,-40,-40,-30], [-30,-40,-40,-50,-50,-40,-40,-30], [-30,-40,-40,-50,-50,-40,-40,-30], [-30,-40,-40,-50,-50,-40,-40,-30], [-20,-30,-30,-40,-40,-30,-30,-20], [-10,-20,-20,-20,-20,-20,-20,-10], [ 20, 20,  0,  0,  0,  0, 20, 20], [ 20, 30, 10,  0,  0, 10, 30, 20]]
}

def fen_to_board(fen):
    """
    Converts a FEN string into an 8x8 list of lists.
    Example: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
    """
    # 1. Isolate the board position (the first segment)
    board_part = fen.split(' ')[0]
    rows = board_part.split('/')

    board = []

    for row in rows:
        board_row = []
        for char in row:
            if char.isdigit():
                # If it's a number (1-8), append that many empty spaces
                board_row.extend([' '] * int(char))
            else:
                # Otherwise, it's a piece (P, p, R, r, etc.)
                board_row.append(char)
        board.append(board_row)

    return board


def load_config():
    default = {
        "last_tactics_target_rating": None,
        "last_pve_depth": 3,
    }
    if not CONFIG_PATH.exists():
        return default
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return default
        default.update({
            "last_tactics_target_rating": data.get("last_tactics_target_rating"),
            "last_pve_depth": data.get("last_pve_depth", 3),
        })
        return default
    except (OSError, json.JSONDecodeError):
        return default


def save_config(config):
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
    except OSError:
        pass


def reset_config():
    try:
        if CONFIG_PATH.exists():
            CONFIG_PATH.unlink()
    except OSError:
        pass

class TacticsEngine:
    def __init__(self, puzzle_list=None, puzzle_path="puzzles.csv", stats_path="user_stats.json", min_rating=None, max_rating=None):
        self.puzzle_path = puzzle_path
        self.stats_path = stats_path
        self.min_rating = min_rating
        self.max_rating = max_rating
        self.puzzles = puzzle_list if puzzle_list is not None else self.load_puzzles()
        self.current_idx = 0
        self.stats = {"correct": 0, "wrong": 0}
        self.step = 0
        self.user_stats = self.load_user_stats()

    def load_puzzles(self):
        if os.path.exists(self.puzzle_path):
            try:
                with open(self.puzzle_path, "r", encoding="utf-8", newline="") as f:
                    reader = csv.DictReader(f)
                    puzzles = []
                    for row in reader:
                        puzzle_id = (row.get("PuzzleId") or row.get("id") or "").strip()
                        fen = (row.get("FEN") or row.get("fen") or "").strip()
                        moves_raw = (row.get("Moves") or row.get("moves") or "").strip()
                        if not puzzle_id or not fen or not moves_raw:
                            continue
                        rating = int(row["Rating"]) if row.get("Rating", "").strip().isdigit() else None
                        if self.min_rating is not None and rating is not None and rating < self.min_rating:
                            continue
                        if self.max_rating is not None and rating is not None and rating > self.max_rating:
                            continue
                        puzzles.append({
                            "id": puzzle_id,
                            "fen": fen,
                            "moves": moves_raw.split(),
                            "rating": rating if rating is not None else row.get("Rating", "").strip(),
                            "rating_deviation": int(row["RatingDeviation"]) if row.get("RatingDeviation", "").strip().isdigit() else row.get("RatingDeviation", "").strip(),
                            "popularity": int(row["Popularity"]) if row.get("Popularity", "").strip().isdigit() else row.get("Popularity", "").strip(),
                            "nb_plays": int(row["NbPlays"]) if row.get("NbPlays", "").strip().isdigit() else row.get("NbPlays", "").strip(),
                            "themes": (row.get("Themes") or "").split(),
                            "source_url": (row.get("GameUrl") or "").strip(),
                            "opening_tags": (row.get("OpeningTags") or "").split(),
                        })
                    return puzzles
            except (OSError, csv.Error, ValueError):
                return []
        json_fallback = self.puzzle_path.rsplit(".", 1)[0] + ".json"
        if not os.path.exists(json_fallback):
            return []
        try:
            with open(json_fallback, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def load_user_stats(self):
        default = {"correct": 0, "wrong": 0, "solved_ids": []}
        if not os.path.exists(self.stats_path):
            return default
        try:
            with open(self.stats_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return default
            data.setdefault("correct", 0)
            data.setdefault("wrong", 0)
            data.setdefault("solved_ids", [])
            return data
        except (OSError, json.JSONDecodeError):
            return default

    def save_user_stats(self):
        try:
            with open(self.stats_path, "w", encoding="utf-8") as f:
                json.dump(self.user_stats, f, indent=2)
        except OSError:
            pass

    def get_next_puzzle(self):
        solved = set(self.user_stats.get("solved_ids", []))
        remaining = [(idx, puzzle) for idx, puzzle in enumerate(self.puzzles) if puzzle.get("id") not in solved]
        if not remaining:
            return None
        self.current_idx, puzzle = random.choice(remaining)
        return puzzle

    def mark_solved(self, puzzle):
        puzzle_id = puzzle.get("id")
        if puzzle_id is not None and puzzle_id not in self.user_stats["solved_ids"]:
            self.user_stats["solved_ids"].append(puzzle_id)
        self.user_stats["correct"] += 1
        self.stats["correct"] += 1
        self.save_user_stats()

    def load_puzzle(self, game_instance):
        puzzle = self.puzzles[self.current_idx]
        game_instance.load_position_from_fen(puzzle["fen"])
        if "turn" in puzzle:
            game_instance.turn = puzzle["turn"]
        self.step = 0
        return puzzle

    def check_move(self, move_str, puzzle):
        moves = puzzle.get("moves", [])
        if self.step >= len(moves):
            return "Solved"
        if move_str == moves[self.step]:
            self.step += 1
            self.stats["correct"] += 1
            self.user_stats["correct"] += 1
            self.save_user_stats()
            return "Correct"
        else:
            self.stats["wrong"] += 1
            self.user_stats["wrong"] += 1
            self.save_user_stats()
            return "Wrong"

    def is_solved(self, puzzle):
        return self.step >= len(puzzle.get("moves", []))

    def record_skip(self):
        self.stats["wrong"] += 1
        self.user_stats["wrong"] += 1
        self.save_user_stats()

    def advance_puzzle(self):
        self.current_idx += 1
        self.step = 0

class ChessGame:
    def __init__(self):
        self.board = self.reset_board()
        self.turn, self.history, self.en_passant_target = 'white', [], None
        self.move_record = []
        self.moved_status = {(0,0):False, (0,4):False, (0,7):False, (7,0):False, (7,4):False, (7,7):False}
        self.ai_color = None
        self.config = load_config()
        self.ai_depth = self.config.get("last_pve_depth", 3)

    def reset_board(self):
        return [['r','n','b','q','k','b','n','r'],['p','p','p','p','p','p','p','p'],[' ']*8,[' ']*8,[' ']*8,[' ']*8,['P','P','P','P','P','P','P','P'],['R','N','B','Q','K','B','N','R']]

    def load_position_from_fen(self, fen):
        parts = fen.split(' ')
        # Update the board
        self.board = fen_to_board(fen)

        # Update whose turn it is
        if len(parts) > 1:
            self.turn = 'white' if parts[1] == 'w' else 'black'

        # Reset history when loading a new puzzle
        self.history = []
        self.move_record = []
        self.en_passant_target = None
        self.moved_status = {(0,0):False, (0,4):False, (0,7):False, (7,0):False, (7,4):False, (7,7):False}

    def apply_uci_move(self, move_str):
        if len(move_str) != 4:
            return False, "Invalid Format."
        try:
            sc, sr, ec, er = ord(move_str[0]) - 97, 8 - int(move_str[1]), ord(move_str[2]) - 97, 8 - int(move_str[3])
            legal_moves = self.get_legal_moves(self.board, self.turn)
            if not any(m == (sr, sc, er, ec) for m in legal_moves):
                return False, "Illegal."
            self.history.append(([r[:] for r in self.board], self.turn, dict(self.moved_status), self.en_passant_target))
            p = self.board[sr][sc]
            if p.lower() == 'p' and (er == 0 or er == 7):
                p = ('Q' if p.isupper() else 'q')
            self.board[er][ec], self.board[sr][sc] = p, ' '
            self.turn = 'black' if self.turn == 'white' else 'white'
            self.move_record.append(move_str)
            return True, ""
        except Exception:
            return False, "Invalid Format."

    def render(self, msg=""):
        os.system('cls' if os.name == 'nt' else 'clear')
        print("\n    a  b  c  d  e  f  g  h")
        for r, row in enumerate(self.board):
            print(f" {8-r} ", end="")
            for c, piece in enumerate(row):
                color = W_SQUARE if (r + c) % 2 == 0 else B_SQUARE
                if piece == ' ':
                    print(f"{color}   {RESET}", end="")
                    continue
                symbol = PIECES['black'].get(piece, PIECES['white'].get(piece, " "))
                piece_color = WHITE_PIECE if piece.isupper() else BLACK_PIECE
                print(f"{color}{piece_color} {symbol} {RESET}", end="")
            print(f" {8-r}")
        print("    a  b  c  d  e  f  g  h\n")
        if msg: print(f" >> {msg}")

    def is_pseudo_legal(self, board, sr, sc, er, ec, color):
        p = board[sr][sc]
        if p == ' ' or (color == 'white' and p.islower()) or (color == 'black' and p.isupper()): return False
        target = board[er][ec]
        if target != ' ' and ((p.isupper() and target.isupper()) or (p.islower() and target.islower())): return False
        dr, dc = er - sr, ec - sc
        abs_dr, abs_dc = abs(dr), abs(dc)
        p_type = p.lower()
        if p_type == 'p':
            dir = -1 if p.isupper() else 1
            if dc == 0 and target == ' ':
                if dr == dir: return True
                if dr == 2 * dir and sr == (6 if p.isupper() else 1) and board[sr + dir][sc] == ' ': return True
            if abs_dc == 1 and dr == dir and (target != ' ' or (er, ec) == self.en_passant_target): return True
            return False
        if p_type == 'n': return (abs_dr, abs_dc) in [(1,2), (2,1)]
        if p_type in 'rbq':
            if p_type == 'r' and dr != 0 and dc != 0: return False
            if p_type == 'b' and abs_dr != abs_dc: return False
            if p_type == 'q' and not (abs_dr == abs_dc or dr == 0 or dc == 0): return False
            sr_dir, sc_dir = (dr // abs_dr if dr != 0 else 0), (dc // abs_dc if dc != 0 else 0)
            cr, cc = sr + sr_dir, sc + sc_dir
            while (cr, cc) != (er, ec):
                if board[cr][cc] != ' ': return False
                cr += sr_dir; cc += sc_dir
            return True
        if p_type == 'k': return abs_dr <= 1 and abs_dc <= 1
        return False

    def is_in_check(self, board, color):
        k_char = 'K' if color == 'white' else 'k'
        kp = next(((r, c) for r in range(8) for c in range(8) if board[r][c] == k_char), None)
        if not kp: return True
        kr, kc = kp
        opp = 'black' if color == 'white' else 'white'
        return any(self.is_pseudo_legal(board, r, c, kr, kc, opp) for r in range(8) for c in range(8))

    def get_legal_moves(self, board, color):
        moves = []
        for r in range(8):
            for c in range(8):
                if (color == 'white' and board[r][c].isupper()) or (color == 'black' and board[r][c].islower()):
                    for er in range(8):
                        for ec in range(8):
                            if self.is_pseudo_legal(board, r, c, er, ec, color):
                                tmp = [row[:] for row in board]
                                tmp[er][ec], tmp[r][c] = tmp[r][c], ' '
                                if not self.is_in_check(tmp, color): moves.append((r, c, er, ec))
        return moves

    def evaluate(self, board):
        material = {'p':-100, 'n':-320, 'b':-330, 'r':-500, 'q':-900, 'k':-20000, 'P':100, 'N':320, 'B':330, 'R':500, 'Q':900, 'K':20000}
        score = 0
        for r in range(8):
            for c in range(8):
                piece = board[r][c]
                if piece == ' ': continue
                score += material[piece]
                # Add PST value
                p_type = piece.upper()
                if piece.isupper():
                    score += PST[p_type][r][c]
                else:
                    # Flip PST for black
                    score -= PST[p_type][7-r][c]
        return score

    def minimax(self, board, depth, alpha, beta, maximizing):
        if depth == 0: return self.evaluate(board)
        mvs = self.get_legal_moves(board, 'white' if maximizing else 'black')
        if not mvs: return 99999 if self.is_in_check(board, 'white') else -99999
        if maximizing:
            mx = -float('inf')
            for m in mvs:
                tmp = [row[:] for row in board]; tmp[m[2]][m[3]], tmp[m[0]][m[1]] = tmp[m[0]][m[1]], ' '
                ev = self.minimax(tmp, depth - 1, alpha, beta, False)
                mx = max(mx, ev); alpha = max(alpha, ev)
                if beta <= alpha: break
            return mx
        else:
            mn = float('inf')
            for m in mvs:
                tmp = [row[:] for row in board]; tmp[m[2]][m[3]], tmp[m[0]][m[1]] = tmp[m[0]][m[1]], ' '
                ev = self.minimax(tmp, depth - 1, alpha, beta, True)
                mn = min(mn, ev); beta = min(beta, ev)
                if beta <= alpha: break
            return mn

    def get_ai_move(self):
        mvs = self.get_legal_moves(self.board, self.turn)
        best, b_val = None, (float('inf') if self.turn == 'black' else -float('inf'))
        for m in mvs:
            tmp = [row[:] for row in self.board]; tmp[m[2]][m[3]], tmp[m[0]][m[1]] = tmp[m[0]][m[1]], ' '
            v = self.minimax(tmp, self.ai_depth, -float('inf'), float('inf'), self.turn == 'black')
            if (self.turn == 'black' and v < b_val) or (self.turn == 'white' and v > b_val):
                b_val, best = v, m
        return f"{chr(best[1]+97)}{8-best[0]}{chr(best[3]+97)}{8-best[2]}"

    def move(self, cmd):
        if cmd.lower() == 'back' and self.history:
            self.board, self.turn, self.moved_status, self.en_passant_target = self.history.pop()
            if self.ai_color and self.history: self.board, self.turn, self.moved_status, self.en_passant_target = self.history.pop()
            return True, ""
        return self.apply_uci_move(cmd)

    def choose_pve_difficulty(self):
        last_depth = self.config.get("last_pve_depth", 3)
        default_choice = {
            2: "1",
            3: "2",
            4: "3",
        }.get(last_depth, "2")
        print("Choose PvE difficulty:")
        print("  1) Easy")
        print("  2) Normal")
        print("  3) Hard")
        print("  4) Custom depth")
        choice = input(f"Difficulty [{default_choice}]: ").strip()
        if not choice:
            choice = default_choice
        if choice == "1":
            depth = 2
        elif choice == "3":
            depth = 4
        elif choice == "4":
            while True:
                raw = input("Enter custom AI depth (1-6 recommended) [3]: ").strip()
                if not raw:
                    depth = 3
                    break
                try:
                    depth = max(1, int(raw))
                    break
                except ValueError:
                    print("Please enter a whole number.")
        else:
            depth = 3
        self.config["last_pve_depth"] = depth
        save_config(self.config)
        return depth

    def reset_saved_defaults(self):
        reset_config()
        self.config = load_config()
        self.ai_depth = self.config.get("last_pve_depth", 3)

    def play_tactics(self, target_rating=None, force_all=False):
        min_rating = max_rating = None
        if target_rating is None and not force_all:
            target_rating = self.config.get("last_tactics_target_rating")
        if target_rating is not None:
            min_rating = target_rating - 100
            max_rating = target_rating + 100
            self.config["last_tactics_target_rating"] = target_rating
            save_config(self.config)

        tactics = TacticsEngine(min_rating=min_rating, max_rating=max_rating)
        if not tactics.puzzles:
            print("No puzzles found. Create puzzles.json first.")
            input("Press Enter to return...")
            return

        while True:
            puzzle = tactics.get_next_puzzle()
            if not puzzle:
                print("All puzzles solved. Nice work.")
                input("Press Enter to return...")
                return

            tactics.load_puzzle(self)
            while True:
                self.render(
                    f"Tactics: {puzzle.get('difficulty', 'Unknown')} | "
                    f"Rating: {puzzle.get('rating', 'Unknown')} | "
                    f"{self.turn.capitalize()} to move | "
                    f"Correct: {tactics.user_stats['correct']} Wrong: {tactics.user_stats['wrong']}"
                )
                cmd = input(f"{self.turn.capitalize()} to move (or type 'skip', 'exit'): ").strip().lower()

                if cmd in ("exit", "quit", "q"):
                    return
                if cmd in ("skip", "s", "next"):
                    expected = puzzle.get("moves", [])[tactics.step] if tactics.step < len(puzzle.get("moves", [])) else "(none)"
                    print(f"Skipped. Expected move: {expected}")
                    tactics.record_skip()
                    input("Press Enter for next puzzle...")
                    tactics.advance_puzzle()
                    break

                result = tactics.check_move(cmd, puzzle)
                if result == "Wrong":
                    print("Wrong move.")
                    input("Press Enter to try again...")
                    continue
                if result == "Solved":
                    tactics.mark_solved(puzzle)
                    print("Puzzle Solved!")
                    input("Press Enter for next puzzle...")
                    tactics.advance_puzzle()
                    break

                if tactics.is_solved(puzzle):
                    tactics.mark_solved(puzzle)
                    print("Puzzle Solved!")
                    input("Press Enter for next puzzle...")
                    tactics.advance_puzzle()
                    break

                if tactics.step < len(puzzle.get("moves", [])):
                    reply = puzzle["moves"][tactics.step]
                    ok, msg = self.apply_uci_move(reply)
                    if not ok:
                        print(f"Puzzle data error: {msg}")
                        input("Press Enter to skip this puzzle...")
                        tactics.record_skip()
                        tactics.advance_puzzle()
                        break
                    tactics.step += 1
                    if tactics.is_solved(puzzle):
                        tactics.mark_solved(puzzle)
                        print("Puzzle Solved!")
                        input("Press Enter for next puzzle...")
                        tactics.advance_puzzle()
                        break

    def play(self):
        os.system('cls' if os.name == 'nt' else 'clear')
        print("=== POSITIONAL CHESS AI ===")
        mode = input("(1) PvP (2) PvE (3) Tactics Training: ")
        if mode == '3':
            self.play_tactics()
            return
        if mode == '2':
            self.ai_color = 'black' if input("Choose color (w/b): ") == 'w' else 'white'
            self.ai_depth = self.choose_pve_difficulty()
        msg = "Ready."
        while True:
            self.render(msg)
            if not self.get_legal_moves(self.board, self.turn): break
            if self.turn == self.ai_color:
                print(" AI thinking..."); _, msg = self.move(self.get_ai_move())
            else:
                success, msg = self.move(input(f"{self.turn.capitalize()} move: ").strip())

if __name__ == "__main__":
    ChessGame().play()
