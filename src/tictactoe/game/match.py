from collections.abc import Sequence
from dataclasses import dataclass
from random import Random
from typing import Any

from .rules import Rules
from .state import O, X, GameState


@dataclass(frozen=True)
class SeriesSummary:
    x_wins: int
    o_wins: int
    draws: int
    games: int


# Cho hai tac nhan dau mot van tu the co ban dau den khi ket thuc
def play_match(
    rules: Rules,
    x_agent: Any,
    o_agent: Any,
    *,
    opening: Sequence[int] = (),
    seed: int = 7,
) -> tuple[GameState, list[Any]]:
    state = GameState.from_moves(rules, opening)
    rng = Random(seed)
    searches: list[Any] = []
    while state.outcome is None:
        agent = x_agent if state.turn == X else o_agent
        result = agent.choose_move(state, rng)
        searches.append(result)
        state = state.apply_move(result.move)
    return state, searches


# Cho hai tac nhan dau nhieu van va tong hop so tran thang/thua/hoa
def play_series(
    rules: Rules,
    x_agent: Any,
    o_agent: Any,
    *,
    games: int = 10,
    opening: Sequence[int] = (),
    seed: int = 7,
) -> SeriesSummary:
    x_wins = o_wins = draws = 0
    for game_index in range(games):
        state, _ = play_match(
            rules,
            x_agent,
            o_agent,
            opening=opening,
            seed=seed + game_index,
        )
        if state.outcome == X:
            x_wins += 1
        elif state.outcome == O:
            o_wins += 1
        else:
            draws += 1
    return SeriesSummary(x_wins=x_wins, o_wins=o_wins, draws=draws, games=games)
