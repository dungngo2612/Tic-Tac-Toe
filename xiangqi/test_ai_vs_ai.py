"""Xiangqi test - AI vs AI."""
from random import Random

from ai.xiangqi_agents import XiangqiMCTSAgent
from game.xiangqi_state import Side, XiangqiState


def test_ai_vs_ai():
    """Test an AI vs AI match."""
    print("\n" + "=" * 50)
    print("TEST: MCTS vs MCTS - voi seed")
    print("=" * 50 + "\n")

    agent_mcts1 = XiangqiMCTSAgent(iterations=5)
    agent_mcts2 = XiangqiMCTSAgent(iterations=5)

    state = XiangqiState()
    rng = Random(42)

    move_count = 0
    max_moves = 5

    while not state.is_terminal() and move_count < max_moves:
        move_count += 1

        print(f"\n--- NUOC {move_count} ---")
        print_board(state)

        try:
            if state.turn == Side.RED:
                print("MCTS1 (DO) dang suy nghi...")
                result = agent_mcts1.select_move(state, rng)
                move = result.move
                print(f"MCTS1 chon: ({move.from_pos} -> {move.to_pos})")
                print(f"  - Gia tri: {result.value:.2f}")
            else:
                print("MCTS2 (DEN) dang suy nghi...")
                result = agent_mcts2.select_move(state, rng)
                move = result.move
                print(f"MCTS2 chon: ({move.from_pos} -> {move.to_pos})")
                print(f"  - Gia tri: {result.value:.2f}")

            state = state.apply_move(move)
        except Exception as e:
            print(f"[ERR] {e}")
            import traceback
            traceback.print_exc()
            break

    print("\n--- KET QUA ---")
    print_board(state)

    winner = state.get_winner()
    if winner == Side.RED:
        print("[OK] MCTS1 (DO) thang!")
    elif winner == Side.BLACK:
        print("[OK] MCTS2 (DEN) thang!")
    else:
        print("[--] Hoa!")

    print(f"\nTong nuoc: {move_count}")


def print_board(state: XiangqiState):
    """Print the board."""
    print("     ", end="")
    for col in range(state.COLS):
        print(f"{col:2d}", end=" ")
    print()

    for row in range(state.ROWS):
        print(f"{row:2d}  ", end="")
        for col in range(state.COLS):
            piece = state.board.get((row, col))
            if piece:
                if piece.side == Side.RED:
                    print(" o", end=" ")
                else:
                    print(" x", end=" ")
            else:
                print(" .", end=" ")
        print()
    print()


if __name__ == "__main__":
    test_ai_vs_ai()
