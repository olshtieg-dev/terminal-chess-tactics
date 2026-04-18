import os
import sys

PIECES = {
    'white': {'P': '♙', 'R': '♖', 'N': '♘', 'B': '♗', 'Q': '♕', 'K': '♔'},
    'black': {'p': '♟', 'r': '♜', 'n': '♞', 'b': '♝', 'q': '♛', 'k': '♚'}
}

W_SQUARE, B_SQUARE, RESET = "\033[48;5;252m\033[38;5;232m", "\033[48;5;238m\033[38;5;255m", "\033[0m"

# --- Piece-Square Tables (White perspective, flip for Black) ---
PST = {
    'P': [ [0,  0,  0,  0,  0,  0,  0,  0], [50, 50, 50, 50, 50, 50, 50, 50], [10, 10, 20, 30, 30, 20, 10, 10], [5,  5, 10, 25, 25, 10,  5,  5], [0,  0,  0, 20, 20,  0,  0,  0], [5, -5,-10,  0,  0,-10, -5,  5], [5, 10, 10,-20,-20, 10, 10,  5], [0,  0,  0,  0,  0,  0,  0,  0]],
    'N': [[-50,-40,-30,-30,-30,-30,-40,-50], [-40,-20,  0,  0,  0,  0,-20,-40], [-30,  0, 10, 15, 15, 10,  0,-30], [-30,  5, 15, 20, 20, 15,  5,-30], [-30,  0, 15, 20, 20, 15,  0,-30], [-30,  5, 10, 15, 15, 10,  5,-30], [-40,-20,  0,  5,  5,  0,-20,-40], [-50,-40,-30,-30,-30,-30,-40,-50]],
    'B': [[-20,-10,-10,-10,-10,-10,-10,-20], [-10,  0,  0,  0,  0,  0,  0,-10], [-10,  0,  5, 10, 10,  5,  0,-10], [-10,  5,  5, 10, 10,  5,  5,-10], [-10,  0, 10, 10, 10, 10,  0,-10], [-10, 10, 10, 10, 10, 10, 10,-10], [-10,  5,  0,  0,  0,  0,  5,-10], [-20,-10,-10,-10,-10,-10,-10,-20]],
    'R': [[ 0,  0,  0,  0,  0,  0,  0,  0], [ 5, 10, 10, 10, 10, 10, 10,  5], [-5,  0,  0,  0,  0,  0,  0, -5], [-5,  0,  0,  0,  0,  0,  0, -5], [-5,  0,  0,  0,  0,  0,  0, -5], [-5,  0,  0,  0,  0,  0,  0, -5], [-5,  0,  0,  0,  0,  0,  0, -5], [ 0,  0,  0,  5,  5,  0,  0,  0]],
    'Q': [[-20,-10,-10, -5, -5,-10,-10,-20], [-10,  0,  0,  0,  0,  0,  0,-10], [-10,  0,  5,  5,  5,  5,  0,-10], [ -5,  0,  5,  5,  5,  5,  0, -5], [  0,  0,  5,  5,  5,  5,  0, -5], [-10,  5,  5,  5,  5,  5,  0,-10], [-10,  0,  5,  0,  0,  0,  0,-10], [-20,-10,-10, -5, -5,-10,-10,-20]],
    'K': [[-30,-40,-40,-50,-50,-40,-40,-30], [-30,-40,-40,-50,-50,-40,-40,-30], [-30,-40,-40,-50,-50,-40,-40,-30], [-30,-40,-40,-50,-50,-40,-40,-30], [-20,-30,-30,-40,-40,-30,-30,-20], [-10,-20,-20,-20,-20,-20,-20,-10], [ 20, 20,  0,  0,  0,  0, 20, 20], [ 20, 30, 10,  0,  0, 10, 30, 20]]
}

class ChessGame:
    def __init__(self):
        self.board = self.reset_board()
        self.turn, self.history, self.en_passant_target = 'white', [], None
        self.moved_status = {(0,0):False, (0,4):False, (0,7):False, (7,0):False, (7,4):False, (7,7):False}
        self.ai_color = None

    def reset_board(self):
        return [['r','n','b','q','k','b','n','r'],['p','p','p','p','p','p','p','p'],[' ']*8,[' ']*8,[' ']*8,[' ']*8,['P','P','P','P','P','P','P','P'],['R','N','B','Q','K','B','N','R']]

    def render(self, msg=""):
        os.system('cls' if os.name == 'nt' else 'clear')
        print("\n    a  b  c  d  e  f  g  h")
        for r, row in enumerate(self.board):
            print(f" {8-r} ", end="")
            for c, piece in enumerate(row):
                color = W_SQUARE if (r + c) % 2 == 0 else B_SQUARE
                symbol = PIECES['black'].get(piece, PIECES['white'].get(piece, " "))
                print(f"{color} {symbol} {RESET}", end="")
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
            v = self.minimax(tmp, 3, -float('inf'), float('inf'), self.turn == 'black')
            if (self.turn == 'black' and v < b_val) or (self.turn == 'white' and v > b_val):
                b_val, best = v, m
        return f"{chr(best[1]+97)}{8-best[0]}{chr(best[3]+97)}{8-best[2]}"

    def move(self, cmd):
        if cmd.lower() == 'back' and self.history:
            self.board, self.turn, self.moved_status, self.en_passant_target = self.history.pop()
            if self.ai_color and self.history: self.board, self.turn, self.moved_status, self.en_passant_target = self.history.pop()
            return True, ""
        try:
            sc, sr, ec, er = ord(cmd[0])-97, 8-int(cmd[1]), ord(cmd[2])-97, 8-int(cmd[3])
            if not any(m == (sr,sc,er,ec) for m in self.get_legal_moves(self.board, self.turn)): return False, "Illegal."
            self.history.append(([r[:] for r in self.board], self.turn, dict(self.moved_status), self.en_passant_target))
            p = self.board[sr][sc]
            if p.lower() == 'p' and (er == 0 or er == 7): p = ('Q' if p.isupper() else 'q')
            self.board[er][ec], self.board[sr][sc] = p, ' '
            self.turn = 'black' if self.turn == 'white' else 'white'
            return True, ""
        except: return False, "Invalid Format."

    def play(self):
        os.system('cls' if os.name == 'nt' else 'clear')
        print("=== POSITIONAL CHESS AI ===")
        mode = input("(1) PvP (2) PvE: ")
        if mode == '2': self.ai_color = 'black' if input("Choose color (w/b): ") == 'w' else 'white'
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