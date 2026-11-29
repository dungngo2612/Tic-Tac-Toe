from random import Random

from ai.xiangqi_agents import XiangqiMCTSAgent, XiangqiMinimaxAgent
from game.xiangqi_state import Move, Piece, PieceType, Side, XiangqiState


# Kiem tra ban co khoi tao du 32 quan va dung vi tri hai vua
def test_board_initialization():
    state = XiangqiState()
    assert len(state.board) == 32
    assert state.turn == Side.RED
    assert not state.is_terminal()
    assert state.board[(1, 4)] == Piece(Side.RED, PieceType.KING)
    assert state.board[(8, 4)] == Piece(Side.BLACK, PieceType.KING)
    red_count = sum(1 for piece in state.board.values() if piece.side == Side.RED)
    black_count = sum(1 for piece in state.board.values() if piece.side == Side.BLACK)
    assert red_count == 16 and black_count == 16


# Kiem tra nuoc hop le khong duoc an quan cung phe
def test_legal_moves_do_not_capture_own_pieces():
    state = XiangqiState()
    legal_moves = state.get_legal_moves()
    assert len(legal_moves) > 0
    for move in legal_moves:
        moving_piece = state.board[move.from_pos]
        assert moving_piece.side == Side.RED
        target_piece = state.board.get(move.to_pos)
        assert target_piece is None or target_piece.side != Side.RED


# Kiem tra luat di cua Ma va truong hop bi can chan Ma
def test_horse_movement_and_leg_blocking():
    board = {
        (1, 4): Piece(Side.RED, PieceType.KING),
        (8, 4): Piece(Side.BLACK, PieceType.KING),
        (5, 4): Piece(Side.RED, PieceType.HORSE),
        (4, 4): Piece(Side.BLACK, PieceType.SOLDIER),
    }
    state = XiangqiState(board, Side.RED)
    horse_moves = {move.to_pos for move in state.get_legal_moves() if move.from_pos == (5, 4)}
    assert (3, 3) not in horse_moves
    assert (3, 5) not in horse_moves
    assert (4, 6) in horse_moves
    assert (6, 6) in horse_moves


# Kiem tra luat di va an quan cua Xe va Phao
def test_chariot_and_cannon_rules():
    board = {
        (1, 4): Piece(Side.RED, PieceType.KING),
        (8, 4): Piece(Side.BLACK, PieceType.KING),
        (5, 0): Piece(Side.RED, PieceType.CHARIOT),
        (5, 3): Piece(Side.BLACK, PieceType.SOLDIER),
        (4, 4): Piece(Side.RED, PieceType.CANNON),
        (4, 5): Piece(Side.RED, PieceType.SOLDIER),
        (4, 7): Piece(Side.BLACK, PieceType.CHARIOT),
        (4, 2): Piece(Side.BLACK, PieceType.HORSE),
    }
    state = XiangqiState(board, Side.RED)
    legal_moves = state.get_legal_moves()

    chariot_moves = {move.to_pos for move in legal_moves if move.from_pos == (5, 0)}
    assert (5, 2) in chariot_moves
    assert (5, 3) in chariot_moves
    assert (5, 4) not in chariot_moves

    cannon_moves = {move.to_pos for move in legal_moves if move.from_pos == (4, 4)}
    assert (4, 7) in cannon_moves
    assert (4, 3) in cannon_moves
    assert (4, 2) not in cannon_moves
    assert (4, 6) not in cannon_moves


# Kiem tra luat di trong cung va luat Binh truoc/sau khi qua song
def test_palace_and_soldier_rules():
    board = {
        (0, 4): Piece(Side.RED, PieceType.KING),
        (0, 3): Piece(Side.RED, PieceType.ADVISOR),
        (2, 3): Piece(Side.RED, PieceType.ELEPHANT),
        (8, 4): Piece(Side.BLACK, PieceType.KING),
        (3, 0): Piece(Side.RED, PieceType.SOLDIER),
        (2, 0): Piece(Side.RED, PieceType.SOLDIER),
    }
    state = XiangqiState(board, Side.RED)
    legal_moves = state.get_legal_moves()

    elephant_moves = {move.to_pos for move in legal_moves if move.from_pos == (2, 3)}
    assert (1, 4) in elephant_moves
    assert (3, 2) not in elephant_moves
    assert (3, 4) not in elephant_moves

    soldier_before_river_moves = {move.to_pos for move in legal_moves if move.from_pos == (3, 0)}
    assert (3, 1) not in soldier_before_river_moves

    soldier_across_river_moves = {move.to_pos for move in legal_moves if move.from_pos == (2, 0)}
    assert (1, 0) in soldier_across_river_moves
    assert (2, 1) in soldier_across_river_moves


# Kiem tra di nuoc ket thuc van va hai agent chon duoc nuoc hop le
def test_apply_move_terminal_and_agents():
    board = {
        (1, 4): Piece(Side.RED, PieceType.KING),
        (8, 4): Piece(Side.BLACK, PieceType.KING),
        (8, 0): Piece(Side.RED, PieceType.CHARIOT),
    }
    state = XiangqiState(board, Side.RED)
    next_state = state.apply_move(Move((8, 0), (8, 4)))
    assert next_state.is_terminal()
    assert next_state.get_winner() == Side.RED
    assert next_state.evaluate() == 10000.0
    assert len(next_state.move_history) == 1

    initial_state = XiangqiState()
    rng = Random(7)
    legal_moves = initial_state.get_legal_moves()
    assert XiangqiMinimaxAgent(depth=1).select_move(initial_state, rng).move in legal_moves
    assert XiangqiMCTSAgent(iterations=5).select_move(initial_state, rng).move in legal_moves


if __name__ == "__main__":
    test_board_initialization()
    test_legal_moves_do_not_capture_own_pieces()
    test_horse_movement_and_leg_blocking()
    test_chariot_and_cannon_rules()
    test_palace_and_soldier_rules()
    test_apply_move_terminal_and_agents()
    print("[OK] Tat ca kiem thu nuoc hop le deu dat!")
