import sys
from pathlib import Path
from random import Random

_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

from ai.caro_agents_thực_tế import (
    AgentMCTS_CờTướng as XiangqiMCTSAgent,
    AgentMinimax_CờTướng as XiangqiMinimaxAgent,
)
from game.caro_thực_tế import Bên as Side, TrạngThái_CờTướng as XiangqiState
from ui.giao_diện_cờ_tướng import (
    GiaoDiện_CờTướng as XiangqiUI,
    GiaoDiện_So_Sánh_Agent as AgentComparisonUI,
)


# Tao agent Minimax hoac MCTS theo lua chon 1/2
def create_agent(choice: str):
    if choice == "1":
        return "Minimax (do sau 2)", XiangqiMinimaxAgent(độ_sâu=2)
    if choice == "2":
        return "MCTS (50 lan lap)", XiangqiMCTSAgent(lần_lặp=50)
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
            human_side = Side.ĐỎ if side_choice == "1" else Side.ĐEN
            break
        print("[!] Vui long nhap 1 hoac 2.")

    state = XiangqiState()
    rng = Random(42)

    while not state.kết_thúc():
        XiangqiUI.hiển_thị_bàn_cờ(state)
        XiangqiUI.hiển_thị_thông_tin_trò_chơi(state)
        if not state._lấy_nước_hợp_lệ():
            print("[!] Khong con nuoc hop le.")
            break

        if state.bên_đi == human_side:
            move = XiangqiUI.nhập_nước(state)
            if move is None:
                print("[*] Ban da thoat van dau.")
                return
        else:
            print(f"[*] {ai_name} dang suy nghi...")
            result = agent.chọn_nước(state, rng)
            move = result.nước
            AgentComparisonUI.hiển_thị_nước_agent(
                ai_name, move, result.giá_trị, result.lần_lặp
            )
        state = state.đi_nước(move)

    XiangqiUI.hiển_thị_bàn_cờ(state)
    XiangqiUI.hiển_thị_thông_tin_trò_chơi(state)
    XiangqiUI.hiển_thị_lịch_sử(state)


# Chay che do hai AI tu dau voi nhau toi da max_moves nuoc
def play_ai_vs_ai(max_moves: int = 40):
    red_name, red_agent = select_agent("DO")
    black_name, black_agent = select_agent("DEN")
    state = XiangqiState()
    rng = Random(42)

    while not state.kết_thúc() and len(state.lịch_sử_nước) < max_moves:
        XiangqiUI.hiển_thị_bàn_cờ(state)
        if not state._lấy_nước_hợp_lệ():
            break
        if state.bên_đi == Side.ĐỎ:
            result = red_agent.chọn_nước(state, rng)
            AgentComparisonUI.hiển_thị_nước_agent(
                f"DO - {red_name}", result.nước, result.giá_trị, result.lần_lặp
            )
        else:
            result = black_agent.chọn_nước(state, rng)
            AgentComparisonUI.hiển_thị_nước_agent(
                f"DEN - {black_name}", result.nước, result.giá_trị, result.lần_lặp
            )
        state = state.đi_nước(result.nước)

    XiangqiUI.hiển_thị_bàn_cờ(state)
    XiangqiUI.hiển_thị_thông_tin_trò_chơi(state)
    XiangqiUI.hiển_thị_thống_kê(
        {
            "Tong so nuoc": len(state.lịch_sử_nước),
            "Ket thuc": "Co" if state.kết_thúc() else f"Dung sau {max_moves} nuoc",
        }
    )


# Chay che do hai nguoi choi dau voi nhau qua terminal
def play_human_vs_human():
    state = XiangqiState()
    while not state.kết_thúc():
        XiangqiUI.hiển_thị_bàn_cờ(state)
        XiangqiUI.hiển_thị_thông_tin_trò_chơi(state)
        move = XiangqiUI.nhập_nước(state)
        if move is None:
            print("[*] Da thoat van dau.")
            return
        state = state.đi_nước(move)

    XiangqiUI.hiển_thị_bàn_cờ(state)
    XiangqiUI.hiển_thị_thông_tin_trò_chơi(state)
    XiangqiUI.hiển_thị_lịch_sử(state)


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
