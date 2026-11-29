"""
Console UI for Xiangqi (10x9 board, 32 pieces).
"""
from typing import Optional

from game.xiangqi_state import Move, Side, XiangqiState


class XiangqiUI:
    """Console UI for Xiangqi."""

    SYMBOLS = {
        "V": "K",
        "T": "A",
        "t": "E",
        "M": "H",
        "X": "R",
        "P": "C",
        "B": "P",
        ".": ".",
    }

    @staticmethod
    def display_board(state: XiangqiState) -> None:
        """Display the current board."""
        print("\n" + "=" * 50)
        print("        BAN CO TUONG THUC TE (10x9)")
        print("=" * 50 + "\n")

        print("     ", end="")
        for col in range(XiangqiState.COLS):
            print(f"{col:2d}", end=" ")
        print()

        for row in range(XiangqiState.ROWS):
            if row in (3, 6):
                print(f"{row:2d}*", end="")
            else:
                print(f"{row:2d} ", end="")

            for col in range(XiangqiState.COLS):
                piece = state.board.get((row, col))
                if piece is None:
                    symbol = "."
                elif piece.side == Side.RED:
                    symbol = piece.piece_type.value.upper()
                else:
                    symbol = piece.piece_type.value.lower()
                print(f" {symbol}", end="")

            if row == 1:
                print("  <- Vua DO", end="")
            elif row == 8:
                print("  <- Vua DEN", end="")
            elif row in (3, 6):
                print("  <- SONG", end="")

            print()

        print("\n" + "=" * 50)
        print("DO: Chu in hoa | DEN: Chu thuong")
        print("=" * 50 + "\n")

    @staticmethod
    def display_game_info(state: XiangqiState) -> None:
        """Display current turn, move count, and game result."""
        current_side = "DO" if state.turn == Side.RED else "DEN"
        print(f"[*] Luot choi: {current_side}")
        print(f"[*] So nuoc da di: {len(state.move_history)}")

        if state.is_terminal():
            winner = state.get_winner()
            if winner == Side.RED:
                print("[OK] DO thang!")
            elif winner == Side.BLACK:
                print("[OK] DEN thang!")
            else:
                print("[--] Hoa!")
        print()

    @staticmethod
    def display_history(state: XiangqiState) -> None:
        """Display move history."""
        if not state.move_history:
            print("[*] Chua co nuoc nao duoc choi.\n")
            return

        print("[*] Lich su nuoc choi:")
        for i, move in enumerate(state.move_history, 1):
            side_label = "DO" if i % 2 == 1 else "DEN"
            r1, c1 = move.from_pos
            r2, c2 = move.to_pos
            print(f"  {i}. {side_label} di: ({r1},{c1}) -> ({r2},{c2})")
        print()

    @staticmethod
    def input_move(state: XiangqiState) -> Optional[Move]:
        """Read and validate a move from user input."""
        print("[?] Dinh dang: 'h1 c1 h2 c2' hoac 'q' de thoat")

        while True:
            try:
                raw_input = input("    Nhap nuoc: ").strip()
                if raw_input.lower() == "q":
                    return None

                parts = raw_input.split()
                if len(parts) != 4:
                    print("    [!] Vui long nhap 4 so: h1 c1 h2 c2")
                    continue

                r1, c1, r2, c2 = map(int, parts)

                if not (
                    0 <= r1 < XiangqiState.ROWS
                    and 0 <= c1 < XiangqiState.COLS
                    and 0 <= r2 < XiangqiState.ROWS
                    and 0 <= c2 < XiangqiState.COLS
                ):
                    print("    [!] Toa do ngoai ban co!")
                    continue

                if (r1, c1) not in state.board:
                    print("    [!] Khong co quan tai vi tri bat dau!")
                    continue

                piece = state.board[(r1, c1)]
                if piece.side != state.turn:
                    print("    [!] Quan nay khong phai cua ban!")
                    continue

                move = Move((r1, c1), (r2, c2))
                if move not in state.get_legal_moves():
                    print("    [!] Nuoc nay khong hop le!")
                    continue

                return move

            except ValueError:
                print("    [!] Vui long nhap so hoac 'q'")

    @staticmethod
    def display_stats(stats: dict) -> None:
        """Display game statistics."""
        print("\n" + "=" * 50)
        print("              THONG KE TRO CHOI")
        print("=" * 50 + "\n")

        for key, value in stats.items():
            print(f"  {key}: {value}")
        print()


class AgentComparisonUI:
    """Console UI for displaying agent move evaluations."""

    @staticmethod
    def display_agent_move(
        agent_name: str, move: Move, value: float, iterations: int = 0
    ) -> None:
        """Display the move chosen by an agent."""
        r1, c1 = move.from_pos
        r2, c2 = move.to_pos
        print(f"[{agent_name}] Chon: ({r1},{c1}) -> ({r2},{c2})")
        if iterations > 0:
            print(f"      Gia tri: {value:.3f} (lan lap: {iterations})")
        else:
            print(f"      Gia tri: {value:.3f}")
