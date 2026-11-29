from random import Random

from ai.caro_agents_thực_tế import (
    AgentMCTS_CờTướng as XiangqiMCTSAgent,
    AgentMinimax_CờTướng as XiangqiMinimaxAgent,
)
from game.caro_thực_tế import (
    Bên as Side,
    LoạiQuân as PieceType,
    Nước as Move,
    Quân as Piece,
    TrạngThái_CờTướng as XiangqiState,
)


# Kiem tra ban co khoi tao du 32 quan va dung vi tri hai vua
def test_board_initialization():
    state = XiangqiState()
    assert len(state.bàn) == 32
    assert state.bên_đi == Side.ĐỎ
    assert not state.kết_thúc()
    assert state.bàn[(1, 4)] == Piece(Side.ĐỎ, PieceType.VUA)
    assert state.bàn[(8, 4)] == Piece(Side.ĐEN, PieceType.VUA)
    red_count = sum(1 for piece in state.bàn.values() if piece.bên == Side.ĐỎ)
    black_count = sum(1 for piece in state.bàn.values() if piece.bên == Side.ĐEN)
    assert red_count == 16 and black_count == 16


# Kiem tra nuoc hop le khong duoc an quan cung phe
def test_legal_moves_do_not_capture_own_pieces():
    state = XiangqiState()
    legal_moves = state._lấy_nước_hợp_lệ()
    assert len(legal_moves) > 0
    for move in legal_moves:
        moving_piece = state.bàn[move.từ_vị_trí]
        assert moving_piece.bên == Side.ĐỎ
        target_piece = state.bàn.get(move.đến_vị_trí)
        assert target_piece is None or target_piece.bên != Side.ĐỎ


# Kiem tra luat di cua Ma va truong hop bi can chan Ma
def test_horse_movement_and_leg_blocking():
    board = {
        (1, 4): Piece(Side.ĐỎ, PieceType.VUA),
        (8, 4): Piece(Side.ĐEN, PieceType.VUA),
        (5, 4): Piece(Side.ĐỎ, PieceType.MÃ),
        (4, 4): Piece(Side.ĐEN, PieceType.BINH),
    }
    state = XiangqiState(board, Side.ĐỎ)
    horse_moves = {move.đến_vị_trí for move in state._lấy_nước_hợp_lệ() if move.từ_vị_trí == (5, 4)}
    assert (3, 3) not in horse_moves
    assert (3, 5) not in horse_moves
    assert (4, 6) in horse_moves
    assert (6, 6) in horse_moves


# Kiem tra luat di va an quan cua Xe va Phao
def test_chariot_and_cannon_rules():
    board = {
        (1, 4): Piece(Side.ĐỎ, PieceType.VUA),
        (8, 4): Piece(Side.ĐEN, PieceType.VUA),
        (5, 0): Piece(Side.ĐỎ, PieceType.XE),
        (5, 3): Piece(Side.ĐEN, PieceType.BINH),
        (4, 4): Piece(Side.ĐỎ, PieceType.PHÁO),
        (4, 5): Piece(Side.ĐỎ, PieceType.BINH),
        (4, 7): Piece(Side.ĐEN, PieceType.XE),
        (4, 2): Piece(Side.ĐEN, PieceType.MÃ),
    }
    state = XiangqiState(board, Side.ĐỎ)
    legal_moves = state._lấy_nước_hợp_lệ()

    chariot_moves = {move.đến_vị_trí for move in legal_moves if move.từ_vị_trí == (5, 0)}
    assert (5, 2) in chariot_moves
    assert (5, 3) in chariot_moves
    assert (5, 4) not in chariot_moves

    cannon_moves = {move.đến_vị_trí for move in legal_moves if move.từ_vị_trí == (4, 4)}
    assert (4, 7) in cannon_moves
    assert (4, 3) in cannon_moves
    assert (4, 2) not in cannon_moves
    assert (4, 6) not in cannon_moves


# Kiem tra luat di trong cung va luat Binh truoc/sau khi qua song
def test_palace_and_soldier_rules():
    board = {
        (0, 4): Piece(Side.ĐỎ, PieceType.VUA),
        (0, 3): Piece(Side.ĐỎ, PieceType.TƯỚNG),
        (2, 3): Piece(Side.ĐỎ, PieceType.TỆ),
        (8, 4): Piece(Side.ĐEN, PieceType.VUA),
        (3, 0): Piece(Side.ĐỎ, PieceType.BINH),
        (2, 0): Piece(Side.ĐỎ, PieceType.BINH),
    }
    state = XiangqiState(board, Side.ĐỎ)
    legal_moves = state._lấy_nước_hợp_lệ()

    elephant_moves = {move.đến_vị_trí for move in legal_moves if move.từ_vị_trí == (2, 3)}
    assert (1, 4) in elephant_moves
    assert (3, 2) not in elephant_moves
    assert (3, 4) not in elephant_moves

    soldier_before_river_moves = {move.đến_vị_trí for move in legal_moves if move.từ_vị_trí == (3, 0)}
    assert (3, 1) not in soldier_before_river_moves

    soldier_across_river_moves = {move.đến_vị_trí for move in legal_moves if move.từ_vị_trí == (2, 0)}
    assert (1, 0) in soldier_across_river_moves
    assert (2, 1) in soldier_across_river_moves


# Kiem tra di nuoc ket thuc van va hai agent chon duoc nuoc hop le
def test_apply_move_terminal_and_agents():
    board = {
        (1, 4): Piece(Side.ĐỎ, PieceType.VUA),
        (8, 4): Piece(Side.ĐEN, PieceType.VUA),
        (8, 0): Piece(Side.ĐỎ, PieceType.XE),
    }
    state = XiangqiState(board, Side.ĐỎ)
    next_state = state.đi_nước(Move((8, 0), (8, 4)))
    assert next_state.kết_thúc()
    assert next_state.lấy_người_thắng() == Side.ĐỎ
    assert next_state.đánh_giá() == 10000.0
    assert len(next_state.lịch_sử_nước) == 1

    initial_state = XiangqiState()
    rng = Random(7)
    legal_moves = initial_state._lấy_nước_hợp_lệ()
    assert XiangqiMinimaxAgent(độ_sâu=1).chọn_nước(initial_state, rng).nước in legal_moves
    assert XiangqiMCTSAgent(lần_lặp=5).chọn_nước(initial_state, rng).nước in legal_moves


if __name__ == "__main__":
    test_board_initialization()
    test_legal_moves_do_not_capture_own_pieces()
    test_horse_movement_and_leg_blocking()
    test_chariot_and_cannon_rules()
    test_palace_and_soldier_rules()
    test_apply_move_terminal_and_agents()
    print("[OK] Tat ca kiem thu nuoc hop le deu dat!")
