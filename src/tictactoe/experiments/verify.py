import argparse
from dataclasses import asdict
import json
from pathlib import Path
import platform
from random import Random
from typing import Any

from ..ai.guarded_agent import GuardedAgent
from ..ai.minimax import MinimaxAgent, SearchResult
from ..cli import coordinate
from ..config import load_verify_config
from ..game.match import play_match
from ..game.rules import Rules
from ..game.state import O, SYMBOLS, X, GameState


class _FallbackRandomAgent:
    # Tac nhan danh ngau nhien du phong neu chua co module random_agent
    def choose_move(self, state: GameState, rng: Random) -> SearchResult:
        moves = state.legal_moves()
        if not moves:
            raise ValueError("Khong con nuoc hop le.")
        return SearchResult(move=rng.choice(moves), reason="random")


# Nap RandomAgent hoac dung ban du phong neu thieu file
def _load_random_agent() -> Any:
    try:
        from ..ai.random_agent import RandomAgent

        return RandomAgent()
    except ImportError:
        return _FallbackRandomAgent()


# Cho primary dau nhieu van doi ben X/O voi opponent va ghi log chi tiet
def _record_series(
    rules: Rules,
    primary: Any,
    opponent: Any,
    *,
    games: int,
    seed: int,
    label: str,
) -> dict[str, Any]:
    wins = draws = losses = 0
    records: list[dict[str, Any]] = []
    for index in range(games):
        primary_side = X if index % 2 == 0 else O
        x_agent, o_agent = (
            (primary, opponent) if primary_side == X else (opponent, primary)
        )
        state, searches = play_match(rules, x_agent, o_agent, seed=seed + index)
        outcome_for_primary = state.outcome * primary_side
        if outcome_for_primary == X:
            wins += 1
            result = "win"
        elif outcome_for_primary == 0:
            draws += 1
            result = "draw"
        else:
            losses += 1
            result = "loss"
        records.append(
            {
                "game": index + 1,
                "primary_side": SYMBOLS[primary_side],
                "result": result,
                "ply": state.ply,
                "moves": [coordinate(s.move, rules.size) for s in searches],
            }
        )
    print(
        f"[{label}] thang={wins}, hoa={draws}, thua={losses} (tong {games} van).",
        flush=True,
    )
    return {
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "games": games,
        "records": records,
    }


# Kiem tra nhanh AI co biet an ngay va chan thua ngay khong
def _check_tactical_invariants(rules: Rules, agent: MinimaxAgent) -> dict[str, bool]:
    rng = Random(7)
    if rules.size == 3 and rules.win_length == 3:
        win_state = GameState.from_moves(rules, (0, 3, 1, 4))
        win_result = agent.choose_move(win_state, rng)

        block_state = GameState.from_moves(rules, (4, 0, 8, 1))
        block_result = agent.choose_move(block_state, rng)

        return {
            "immediate_win": win_result.move == 2 and win_result.reason == "win",
            "immediate_block": block_result.move == 2 and block_result.reason == "block",
        }

    win_state = GameState.from_moves(rules, (108, 0, 109, 1, 110, 2, 111, 3))
    win_result = agent.choose_move(win_state, rng)

    block_state = GameState.from_moves(rules, (0, 60, 1, 80, 3, 101, 4))
    block_result = agent.choose_move(block_state, rng)

    return {
        "immediate_win": win_result.move in (107, 112) and win_result.reason == "win",
        "immediate_block": block_result.move == 2 and block_result.reason == "block",
    }


# Chay toan bo quy trinh kiem chung va xuat bao cao JSON
def run(output: Path | None = None, config: Path | None = None) -> dict[str, Any]:
    cfg = load_verify_config(config)
    rules = Rules(size=cfg.size, win_length=cfg.win_length)
    target = output or cfg.output

    minimax = MinimaxAgent(
        depth=cfg.minimax_depth,
        candidate_limit=cfg.candidate_limit,
        prioritize_forks=True,
    )
    guarded = GuardedAgent(
        MinimaxAgent(
            depth=cfg.guarded_depth,
            candidate_limit=cfg.candidate_limit,
            prioritize_forks=True,
        )
    )
    random_agent = _load_random_agent()

    self_state, self_searches = play_match(rules, minimax, minimax, seed=cfg.seed)
    self_play = {
        "result": "draw" if self_state.outcome == 0 else SYMBOLS[self_state.outcome],
        "ply": self_state.ply,
        "moves": [coordinate(s.move, rules.size) for s in self_searches],
    }
    print(
        f"[Minimax vs Minimax] ket qua={self_play['result']} sau {self_state.ply} nuoc.",
        flush=True,
    )

    vs_guarded = _record_series(
        rules,
        minimax,
        guarded,
        games=cfg.games,
        seed=cfg.seed,
        label="Minimax vs Guarded",
    )
    vs_random = _record_series(
        rules,
        minimax,
        random_agent,
        games=cfg.random_games,
        seed=cfg.seed + 100,
        label="Minimax vs Random",
    )
    invariants = _check_tactical_invariants(rules, minimax)

    passed = (
        self_state.outcome is not None
        and vs_random["losses"] == 0
        and all(invariants.values())
    )

    summary = {
        "python": platform.python_version(),
        "rules": asdict(rules),
        "seed": cfg.seed,
        "minimax": asdict(minimax),
        "self_play": self_play,
        "vs_guarded": vs_guarded,
        "vs_random": vs_random,
        "invariants": invariants,
        "passed": passed,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"Kiem chung {rules.size}x{rules.size} (thang {rules.win_length}): "
        f"{'DAT' if passed else 'KHONG DAT'} -> {target}",
        flush=True,
    )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Kiem chung 15x15 thang 5 quan cho Caro")
    parser.add_argument(
        "--output", type=Path, default=Path("results/raw/stage1/verify_3x3.json")
    )
    parser.add_argument("--config", type=Path, default=Path("configs/verify_3x3.toml"))
    args = parser.parse_args()
    run(args.output, args.config)
