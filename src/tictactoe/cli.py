import argparse
from dataclasses import dataclass
from random import Random
import re
from typing import Any

from .ai.guarded_agent import GuardedAgent
from .ai.minimax import MinimaxAgent, SearchResult
from .game.rules import Rules
from .game.state import EMPTY, O, SYMBOLS, X, GameState

# Kiem tra xem cell nam trong ban co hay khong
# Doi chi so o thanh toa do dang chu+so (vd H8)
def coordinate(cell: int, size: int) -> str: 
    if not 0 <= cell < size * size:
        raise ValueError(f"Chi so o ngoai ban co {size}x{size}: {cell}")
    row, col = divmod(cell, size)
    return f"{chr(ord('A') + col)}{row + 1}"

# Kiem tra toa do nhap vao co hop le hay khong
# Doc chuoi toa do nguoi dung nhap thanh chi so o tren ban co
def parse_coordinate(text: str, size: int) -> int: 
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Toa do rong.")

    alpha_match = re.fullmatch(r"([A-Za-z])\s*(\d+)", cleaned)
    if alpha_match:
        col = ord(alpha_match.group(1).upper()) - ord("A")
        row = int(alpha_match.group(2)) - 1
    else:
        parts = re.split(r"[\s,]+", cleaned)
        if len(parts) != 2 or not all(re.fullmatch(r"\d+", p) for p in parts):
            raise ValueError(f"Dinh dang toa do khong hop le: {text!r}")
        row, col = int(parts[0]), int(parts[1])

    if not (0 <= row < size and 0 <= col < size):
        raise ValueError(f"Toa do ngoai ban co {size}x{size}: {text!r}")
    return row * size + col

# Hien thi ban co ra terminal
# Ve ban co hien tai thanh chuoi ASCII de in ra terminal
def render_board(state: GameState) -> str: 
    size = state.rules.size
    header = "    " + " ".join(f"{chr(ord('A') + c):>2}" for c in range(size))
    lines = [header]
    for row in range(size):
        marks = []
        for col in range(size):
            cell = row * size + col
            mark = state.board[cell]
            symbol = SYMBOLS.get(mark, ".") if mark != EMPTY else "."
            marks.append(f"{symbol:>2}")
        lines.append(f"{row + 1:>2}  " + " ".join(marks))
    return "\n".join(lines)

# Nguoi dung nhap nuoc di
@dataclass
class HumanAgent:
    # Hoi nguoi choi nhap nuoc di hop le tu ban phim
    def choose_move(self, state: GameState, rng: Random | None = None) -> SearchResult: 
        size = state.rules.size
        legal = set(state.legal_moves())
        prompt = f"Nuoc di cho {SYMBOLS[state.turn]} (vd H8 hoac 'hang cot', 'q' thoat): "
        while True:
            raw = input(prompt).strip()
            if raw.lower() in {"q", "quit", "exit"}:
                raise KeyboardInterrupt
            try:
                move = parse_coordinate(raw, size)
            except ValueError as exc:
                print(f"Toa do khong hop le: {exc}")
                continue
            if move not in legal:
                print("O nay da co quan hoac khong hop le.")
                continue
            return SearchResult(move=move, reason="human")

# Tạo tac nhan
# Tao tac nhan choi co theo ten (human, minimax, guarded, mcts, random)
def make_agent(name: str, *, depth: int = 4, seed: int = 7) -> Any: 
    key = name.lower()
    if key == "human":
        return HumanAgent()
    if key == "minimax":
        return MinimaxAgent(depth=depth)
    if key == "guarded":
        return GuardedAgent(MinimaxAgent(depth=depth))
    if key == "mcts":
        from .ai.mcts import MCTSAgent

        return MCTSAgent()
    if key == "random":
        from .ai.random_agent import RandomAgent

        return RandomAgent()
    raise ValueError(f"Loai tac nhan khong hop le: {name!r}")

# Vong lap chinh
# Chay vong lap van dau tren terminal giua hai tac nhan
def play_interactive( 
    rules: Rules, x_agent: Any, o_agent: Any, *, seed: int = 7
) -> int:
    state = GameState.empty(rules)
    rng = Random(seed)
    print(f"Bat dau van {rules.size}x{rules.size} (thang {rules.win_length} lien tiep).")
    print(render_board(state))

    try:
        while state.outcome is None:
            agent = x_agent if state.turn == X else o_agent
            side = SYMBOLS[state.turn]
            result = agent.choose_move(state, rng)
            coord = coordinate(result.move, rules.size)
            state = state.apply_move(result.move)
            print(f"\n[{side}] di {coord} (nuoc #{state.ply})")
            print(render_board(state))
    except KeyboardInterrupt:
        print("\nDa dung van dau.")
        return 0

    if state.outcome == 0:
        print("\nKet qua: Hoa!")
    else:
        print(f"\nKet qua: {SYMBOLS[state.outcome]} thang sau {state.ply} nuoc!")
    return 0

# Cau hinh tham so
# Tao bo doc tham so dong lenh cho CLI
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Choi Co Caro / Tic-Tac-Toe qua terminal")
    parser.add_argument("--size", type=int, default=15, help="Kich thuoc ban co (mac dinh: 15)")
    parser.add_argument("--win-length", type=int, default=5, help="So quan lien tiep de thang")
    parser.add_argument("--x-agent", default="human", help="Tac nhan cam X (human/minimax/guarded/mcts/random)")
    parser.add_argument("--o-agent", default="minimax", help="Tac nhan cam O (human/minimax/guarded/mcts/random)")
    parser.add_argument("--depth", type=int, default=4, help="Do sau Minimax")
    parser.add_argument("--seed", type=int, default=7, help="Seed ngau nhien")
    return parser

# Main
# Diem vao chinh: doc tham so, tao luat + tac nhan roi choi
def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    rules = Rules(size=args.size, win_length=args.win_length)
    x_agent = make_agent(args.x_agent, depth=args.depth, seed=args.seed)
    o_agent = make_agent(args.o_agent, depth=args.depth, seed=args.seed)
    return play_interactive(rules, x_agent, o_agent, seed=args.seed)


if __name__ == "__main__":
    raise SystemExit(main())
