"""
Xiangqi game state and full movement rules.
10x9 board, 32 pieces (King, Advisor, Elephant, Horse, Chariot, Cannon, Soldier).
"""
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Tuple


class PieceType(Enum):
    KING = "V"
    ADVISOR = "T"
    ELEPHANT = "t"
    HORSE = "M"
    CHARIOT = "X"
    CANNON = "P"
    SOLDIER = "B"


class Side(Enum):
    RED = 1
    BLACK = -1


@dataclass
class Piece:
    """A piece on the Xiangqi board."""
    side: Side
    piece_type: PieceType

    def __repr__(self) -> str:
        prefix = "R" if self.side == Side.RED else "B"
        return f"{prefix}{self.piece_type.value}"


@dataclass
class Move:
    """A move from (from_row, from_col) to (to_row, to_col)."""
    from_pos: Tuple[int, int]
    to_pos: Tuple[int, int]

    def __repr__(self) -> str:
        r1, c1 = self.from_pos
        r2, c2 = self.to_pos
        return f"({r1},{c1})->({r2},{c2})"


class XiangqiState:
    """
    Xiangqi board state:
    - Board: 10x9 (10 rows, 9 cols)
    - Rows 0-2: Red palace
    - Rows 7-9: Black palace
    - Cols 3-5: Palace columns
    """

    ROWS = 10
    COLS = 9

    def __init__(self, board: Optional[dict] = None, turn: Side = Side.RED):
        if board is None:
            self.board = self._init_board()
        else:
            self.board = board.copy()

        self.turn = turn
        self.move_history: List[Move] = []

    def _init_board(self) -> dict:
        """Initialize the starting board configuration."""
        board = {}

        # Red (rows 0-3)
        board[(1, 4)] = Piece(Side.RED, PieceType.KING)
        board[(0, 3)] = Piece(Side.RED, PieceType.ADVISOR)
        board[(0, 5)] = Piece(Side.RED, PieceType.ADVISOR)
        board[(2, 3)] = Piece(Side.RED, PieceType.ELEPHANT)
        board[(2, 5)] = Piece(Side.RED, PieceType.ELEPHANT)
        board[(0, 1)] = Piece(Side.RED, PieceType.HORSE)
        board[(0, 7)] = Piece(Side.RED, PieceType.HORSE)
        board[(0, 0)] = Piece(Side.RED, PieceType.CHARIOT)
        board[(0, 8)] = Piece(Side.RED, PieceType.CHARIOT)
        board[(2, 1)] = Piece(Side.RED, PieceType.CANNON)
        board[(2, 7)] = Piece(Side.RED, PieceType.CANNON)
        for col in [0, 2, 4, 6, 8]:
            board[(3, col)] = Piece(Side.RED, PieceType.SOLDIER)

        # Black (rows 6-9)
        board[(8, 4)] = Piece(Side.BLACK, PieceType.KING)
        board[(9, 3)] = Piece(Side.BLACK, PieceType.ADVISOR)
        board[(9, 5)] = Piece(Side.BLACK, PieceType.ADVISOR)
        board[(7, 3)] = Piece(Side.BLACK, PieceType.ELEPHANT)
        board[(7, 5)] = Piece(Side.BLACK, PieceType.ELEPHANT)
        board[(9, 1)] = Piece(Side.BLACK, PieceType.HORSE)
        board[(9, 7)] = Piece(Side.BLACK, PieceType.HORSE)
        board[(9, 0)] = Piece(Side.BLACK, PieceType.CHARIOT)
        board[(9, 8)] = Piece(Side.BLACK, PieceType.CHARIOT)
        board[(7, 1)] = Piece(Side.BLACK, PieceType.CANNON)
        board[(7, 7)] = Piece(Side.BLACK, PieceType.CANNON)
        for col in [0, 2, 4, 6, 8]:
            board[(6, col)] = Piece(Side.BLACK, PieceType.SOLDIER)

        return board

    def _in_palace(self, row: int, col: int, side: Side) -> bool:
        """Check whether (row, col) is inside the given side's palace."""
        if side == Side.RED:
            return 0 <= row <= 2 and 3 <= col <= 5
        return 6 <= row <= 9 and 3 <= col <= 5

    def _can_horse_move(self, from_r: int, from_c: int, to_r: int, to_c: int) -> bool:
        """Check L-shaped horse move and verify the leg is not blocked."""
        dr = abs(to_r - from_r)
        dc = abs(to_c - from_c)

        if not ((dr == 2 and dc == 1) or (dr == 1 and dc == 2)):
            return False

        if dr == 2:
            block_r = from_r + (1 if to_r > from_r else -1)
            block_c = from_c
        else:
            block_r = from_r
            block_c = from_c + (1 if to_c > from_c else -1)

        return (block_r, block_c) not in self.board

    def _can_cannon_capture(self, from_r: int, from_c: int, to_r: int, to_c: int) -> bool:
        """Check whether a cannon has exactly one screen piece between source and target."""
        if from_r != to_r and from_c != to_c:
            return False

        pieces_between = 0
        if from_r == to_r:
            c_min, c_max = min(from_c, to_c), max(from_c, to_c)
            for c in range(c_min + 1, c_max):
                if (from_r, c) in self.board:
                    pieces_between += 1
        else:
            r_min, r_max = min(from_r, to_r), max(from_r, to_r)
            for r in range(r_min + 1, r_max):
                if (r, from_c) in self.board:
                    pieces_between += 1

        return pieces_between == 1

    def get_legal_moves(self) -> List[Move]:
        """Generate all legal moves for the current side."""
        moves = []

        for (r, c), piece in self.board.items():
            if piece.side != self.turn:
                continue

            if piece.piece_type in (PieceType.KING, PieceType.ADVISOR):
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr == 0 and dc == 0:
                            continue
                        nr, nc = r + dr, c + dc
                        if self._in_palace(nr, nc, piece.side):
                            moves.append(Move((r, c), (nr, nc)))

            elif piece.piece_type == PieceType.ELEPHANT:
                for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                    nr, nc = r + dr, c + dc
                    if self._in_palace(nr, nc, piece.side):
                        moves.append(Move((r, c), (nr, nc)))

            elif piece.piece_type == PieceType.CHARIOT:
                for nr in range(self.ROWS):
                    if nr == r:
                        continue
                    r_min, r_max = min(r, nr), max(r, nr)
                    if not any((r2, c) in self.board for r2 in range(r_min + 1, r_max)):
                        moves.append(Move((r, c), (nr, c)))
                for nc in range(self.COLS):
                    if nc == c:
                        continue
                    c_min, c_max = min(c, nc), max(c, nc)
                    if not any((r, c2) in self.board for c2 in range(c_min + 1, c_max)):
                        moves.append(Move((r, c), (r, nc)))

            elif piece.piece_type == PieceType.HORSE:
                for nr, nc in (
                    (r - 2, c - 1), (r - 2, c + 1), (r - 1, c - 2), (r - 1, c + 2),
                    (r + 1, c - 2), (r + 1, c + 2), (r + 2, c - 1), (r + 2, c + 1),
                ):
                    if 0 <= nr < self.ROWS and 0 <= nc < self.COLS:
                        if self._can_horse_move(r, c, nr, nc):
                            moves.append(Move((r, c), (nr, nc)))

            elif piece.piece_type == PieceType.CANNON:
                # Non-capturing moves
                for nr in range(self.ROWS):
                    if nr == r or (nr, c) in self.board:
                        continue
                    r_min, r_max = min(r, nr), max(r, nr)
                    if not any((r2, c) in self.board for r2 in range(r_min + 1, r_max)):
                        moves.append(Move((r, c), (nr, c)))
                for nc in range(self.COLS):
                    if nc == c or (r, nc) in self.board:
                        continue
                    c_min, c_max = min(c, nc), max(c, nc)
                    if not any((r, c2) in self.board for c2 in range(c_min + 1, c_max)):
                        moves.append(Move((r, c), (r, nc)))

                # Capturing moves (requires exactly one screen)
                for nr in range(self.ROWS):
                    if nr == r or (nr, c) not in self.board:
                        continue
                    if self.board[(nr, c)].side != piece.side and self._can_cannon_capture(r, c, nr, c):
                        moves.append(Move((r, c), (nr, c)))
                for nc in range(self.COLS):
                    if nc == c or (r, nc) not in self.board:
                        continue
                    if self.board[(r, nc)].side != piece.side and self._can_cannon_capture(r, c, r, nc):
                        moves.append(Move((r, c), (r, nc)))

            elif piece.piece_type == PieceType.SOLDIER:
                across_river = not (3 <= r <= 5)
                dr = -1 if piece.side == Side.RED else 1
                nr, nc = r + dr, c
                if 0 <= nr < self.ROWS:
                    moves.append(Move((r, c), (nr, nc)))

                if across_river:
                    for dc in (-1, 1):
                        nr, nc = r, c + dc
                        if 0 <= nr < self.ROWS and 0 <= nc < self.COLS:
                            moves.append(Move((r, c), (nr, nc)))

        # Filter out out-of-bounds moves and self-captures
        legal_moves = []
        for move in moves:
            to_r, to_c = move.to_pos
            if to_r < 0 or to_r >= self.ROWS or to_c < 0 or to_c >= self.COLS:
                continue
            target = self.board.get((to_r, to_c))
            if target and target.side == self.turn:
                continue
            legal_moves.append(move)

        return legal_moves

    def apply_move(self, move: Move) -> "XiangqiState":
        """Apply a move and return the resulting state."""
        new_board = self.board.copy()
        new_board.pop(move.to_pos, None)
        piece = new_board.pop(move.from_pos)
        new_board[move.to_pos] = piece

        next_side = Side.BLACK if self.turn == Side.RED else Side.RED
        next_state = XiangqiState(new_board, next_side)
        next_state.move_history = self.move_history + [move]
        return next_state

    def is_terminal(self) -> bool:
        """Check whether the game has ended (a king has been captured)."""
        red_has_king = any(p.piece_type == PieceType.KING for p in self.board.values() if p.side == Side.RED)
        black_has_king = any(p.piece_type == PieceType.KING for p in self.board.values() if p.side == Side.BLACK)
        return not (red_has_king and black_has_king)

    def get_winner(self) -> Optional[Side]:
        """Return the winning side if the game is terminal, otherwise None."""
        if not self.is_terminal():
            return None

        red_has_king = any(p.piece_type == PieceType.KING for p in self.board.values() if p.side == Side.RED)
        black_has_king = any(p.piece_type == PieceType.KING for p in self.board.values() if p.side == Side.BLACK)

        if red_has_king and not black_has_king:
            return Side.RED
        if black_has_king and not red_has_king:
            return Side.BLACK
        return None

    def evaluate(self) -> float:
        """
        Evaluate the board state.
        RED (maximizing): positive; BLACK (minimizing): negative.
        """
        winner = self.get_winner()
        if winner == Side.RED:
            return 10000.0
        if winner == Side.BLACK:
            return -10000.0

        piece_values = {
            PieceType.KING: 500,
            PieceType.ADVISOR: 100,
            PieceType.ELEPHANT: 50,
            PieceType.CHARIOT: 400,
            PieceType.HORSE: 300,
            PieceType.CANNON: 300,
            PieceType.SOLDIER: 100,
        }

        score = 0.0
        for piece in self.board.values():
            val = piece_values[piece.piece_type]
            score += val if piece.side == Side.RED else -val
        return score

    def format_board(self) -> str:
        """Return an ASCII representation of the board."""
        lines = ["    " + " ".join(f"{i:2d}" for i in range(self.COLS))]
        for r in range(self.ROWS):
            line = f"{r:2d} "
            for c in range(self.COLS):
                piece = self.board.get((r, c))
                if piece:
                    prefix = "R" if piece.side == Side.RED else "B"
                    line += f"{prefix}{piece.piece_type.value:1s} "
                else:
                    line += " .  "
            lines.append(line)
        return "\n".join(lines)

    def __repr__(self) -> str:
        return self.format_board()
