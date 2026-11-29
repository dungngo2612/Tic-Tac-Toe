import sys
from pathlib import Path
from random import Random

_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

from ai.xiangqi_agents import XiangqiMCTSAgent, XiangqiMinimaxAgent
from game.xiangqi_state import Side, XiangqiState
from ui.xiangqi_cli import AgentComparisonUI, XiangqiUI


# Tao agent Minimax hoac MCTS theo lua chon 1/2
def create_agent(choice: str):
    if choice == "1":
        return "Minimax (do sau 2)", XiangqiMinimaxAgent(depth=2)
    if choice == "2":
        return "MCTS (50 lan lap)", XiangqiMCTSAgent(iterations=50)
    raise ValueError("Lua chon agent khong hop le.")


# Hoi nguoi dung chon loai AI cho ben duoc gan nhan
def select_agent(label: str):
    while True:
        print(f"\nChon AI cho {label}:")
        print("  1. Minimax + Alpha-Beta")
        print("  2. MCTS + UCT")
        choice = input("Nhap lua chon (1/2): ").strip()
        try:
            return create_agent(choice)
        except ValueError as err:
            print(f"[!] {err}")


# Chay che do nguoi choi dau voi AI
def play_human_vs_ai():
    ai_name, agent = select_agent("AI")
    while True:
        side_choice = input("Ban muon cam quan nao? (1: DO di truoc, 2: DEN di sau): ").strip()
        if side_choice in {"1", "2"}:
            human_side = Side.RED if side_choice == "1" else Side.BLACK
            break
        print("[!] Vui long nhap 1 hoac 2.")

    state = XiangqiState()
    rng = Random(42)

    while not state.is_terminal():
        XiangqiUI.display_board(state)
        XiangqiUI.display_game_info(state)
        if not state.get_legal_moves():
            print("[!] Khong con nuoc hop le.")
            break

        if state.turn == human_side:
            move = XiangqiUI.input_move(state)
            if move is None:
                print("[*] Ban da thoat van dau.")
                return
        else:
            print(f"[*] {ai_name} dang suy nghi...")
            result = agent.select_move(state, rng)
            move = result.move
            AgentComparisonUI.display_agent_move(
                ai_name, move, result.value, result.iterations
            )
        state = state.apply_move(move)

    XiangqiUI.display_board(state)
    XiangqiUI.display_game_info(state)
    XiangqiUI.display_history(state)


# Chay che do hai AI tu dau voi nhau toi da max_moves nuoc
def play_ai_vs_ai(max_moves: int = 40):
    red_name, red_agent = select_agent("DO")
    black_name, black_agent = select_agent("DEN")
    state = XiangqiState()
    rng = Random(42)

    while not state.is_terminal() and len(state.move_history) < max_moves:
        XiangqiUI.display_board(state)
        if not state.get_legal_moves():
            break
        if state.turn == Side.RED:
            result = red_agent.select_move(state, rng)
            AgentComparisonUI.display_agent_move(
                f"DO - {red_name}", result.move, result.value, result.iterations
            )
        else:
            result = black_agent.select_move(state, rng)
            AgentComparisonUI.display_agent_move(
                f"DEN - {black_name}", result.move, result.value, result.iterations
            )
        state = state.apply_move(result.move)

    XiangqiUI.display_board(state)
    XiangqiUI.display_game_info(state)
    XiangqiUI.display_stats(
        {
            "Tong so nuoc": len(state.move_history),
            "Ket thuc": "Co" if state.is_terminal() else f"Dung sau {max_moves} nuoc",
        }
    )


# Chay che do hai nguoi choi dau voi nhau qua terminal
def play_human_vs_human():
    state = XiangqiState()
    while not state.is_terminal():
        XiangqiUI.display_board(state)
        XiangqiUI.display_game_info(state)
        move = XiangqiUI.input_move(state)
        if move is None:
            print("[*] Da thoat van dau.")
            return
        state = state.apply_move(move)

    XiangqiUI.display_board(state)
    XiangqiUI.display_game_info(state)
    XiangqiUI.display_history(state)


# Menu chinh cho phep chon che do choi co tuong
def main():
    while True:
        print("\n" + "=" * 50)
        print("           CO TUONG THUC TE (10x9)")
        print("=" * 50)
        print("  1. Nguoi vs AI")
        print("  2. AI vs AI")
        print("  3. Nguoi vs Nguoi")
        print("  0. Thoat")
        mode_choice = input("Chon che do: ").strip()
        if mode_choice == "1":
            play_human_vs_ai()
        elif mode_choice == "2":
            play_ai_vs_ai()
        elif mode_choice == "3":
            play_human_vs_human()
        elif mode_choice == "0":
            print("Tam biet!")
            break
        else:
            print("[!] Lua chon khong hop le.")


if __name__ == "__main__":
    main()
