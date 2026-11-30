"""Uniform random baseline."""

from random import Random
from time import perf_counter

from ..game.state import GameState
from .agent import SearchResult, SeededAgent


class RandomAgent(SeededAgent):
    def choose_move(self, state: GameState, rng: Random) -> SearchResult:
        started = perf_counter()
        moves = state.legal_moves()
        if not moves:
            raise ValueError("Ván đấu không còn nước hợp lệ.")
        return SearchResult(rng.choice(moves), perf_counter() - started)
