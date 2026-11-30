from dataclasses import dataclass
from random import Random
from time import perf_counter
from typing import Any

from ..game.state import GameState
from .evaluation import WIN_SCORE, evaluate
from .minimax import SearchResult, immediate_winning_moves


@dataclass
class GuardedAgent:
    base: Any
    check_win: bool = True
    check_block: bool = True
    filter_blunders: bool = True

    # Boc tac nhan goc: uu tien an ngay, chan thua ngay va loc nuoc tu sat
    def choose_move(self, state: GameState, rng: Random | None = None) -> SearchResult:
        if state.outcome is not None:
            raise ValueError("Khong the chon nuoc khi van dau da ket thuc.")
        started = perf_counter()
        rng = rng or Random(7)
        perspective = state.turn

        if self.check_win:
            wins = immediate_winning_moves(state, perspective)
            if wins:
                return SearchResult(
                    move=wins[0],
                    score=WIN_SCORE - state.ply - 1,
                    nodes=1,
                    elapsed=perf_counter() - started,
                    completed_depth=1,
                    timed_out=False,
                    reason="win",
                )

        if self.check_block:
            blocks = immediate_winning_moves(state, -perspective)
            if len(blocks) == 1:
                return SearchResult(
                    move=blocks[0],
                    score=evaluate(state.apply_move(blocks[0]), perspective),
                    nodes=1,
                    elapsed=perf_counter() - started,
                    completed_depth=1,
                    timed_out=False,
                    reason="block",
                )
            if len(blocks) > 1:
                best_block = max(
                    blocks,
                    key=lambda m: evaluate(state.apply_move(m), perspective),
                )
                return SearchResult(
                    move=best_block,
                    score=-(WIN_SCORE - state.ply - 2),
                    nodes=len(blocks),
                    elapsed=perf_counter() - started,
                    completed_depth=1,
                    timed_out=False,
                    reason="forced_loss",
                )

        result = self.base.choose_move(state, rng)
        if not self.filter_blunders:
            return result

        child = state.apply_move(result.move)
        if child.outcome is None and immediate_winning_moves(child, -perspective):
            safe_moves = [
                move
                for move in state.legal_moves()
                if not immediate_winning_moves(state.apply_move(move), -perspective)
            ]
            if safe_moves:
                best_safe = max(
                    safe_moves,
                    key=lambda m: evaluate(state.apply_move(m), perspective),
                )
                return SearchResult(
                    move=best_safe,
                    score=evaluate(state.apply_move(best_safe), perspective),
                    nodes=getattr(result, "nodes", 0) + len(safe_moves),
                    elapsed=perf_counter() - started,
                    completed_depth=getattr(result, "completed_depth", 1),
                    timed_out=getattr(result, "timed_out", False),
                    reason="guard_safe",
                )

        return result
