"""Search contract shared by interactive play and experiments."""

from abc import abstractmethod
from dataclasses import dataclass
from random import Random
from typing import Protocol

from ..game.state import GameState


@dataclass(frozen=True, slots=True, init=False)
class MoveStat:
    move: int
    visits: int
    wins: float
    mean: float

    def __init__(self, move: int, visits: int, mean: float | None = None, *, wins: float | None = None):
        """Search supplies the exact reward sum. Older callers may supply a mean."""
        if wins is None:
            if mean is None:
                raise ValueError("Cần truyền wins hoặc mean cho thống kê nước đi.")
            wins = visits * mean
        object.__setattr__(self, "move", move)
        object.__setattr__(self, "visits", visits)
        object.__setattr__(self, "wins", wins)
        object.__setattr__(self, "mean", wins / visits if visits else 0.0)


@dataclass(frozen=True, slots=True)
class SearchResult:
    """Elapsed time is in seconds. Nodes include the root and evaluated leaves."""

    move: int
    elapsed: float = 0.0
    nodes: int = 0
    cutoffs: int = 0
    rollouts: int = 0
    score: int | None = None
    max_visits: int | None = None
    max_mean: int | None = None
    root: tuple[MoveStat, ...] = ()
    reason: str | None = None
    iterations: int = 0
    completed_depth: int = 0
    timed_out: bool = False


class Agent(Protocol):
    """Choose one legal move using the caller's RNG. Terminal states have no move."""

    @abstractmethod
    def choose_move(self, state: GameState, rng: Random) -> SearchResult: ...


class SeededAgent(Agent):
    """Compatibility adapter for callers that previously passed an integer seed."""

    def choose(self, state: GameState, seed: int = 0) -> SearchResult:
        return self.choose_move(state, Random(seed))
