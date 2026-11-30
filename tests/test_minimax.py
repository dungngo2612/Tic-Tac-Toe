from dataclasses import dataclass
from random import Random

from tictactoe.ai.guarded_agent import GuardedAgent
from tictactoe.ai.minimax import MinimaxAgent, SearchResult
from tictactoe.game.rules import Rules
from tictactoe.game.state import GameState


@dataclass
class _ScriptedAgent:
    move: int

    # Tra ve nuoc di co dinh de gia lap agent trong test
    def choose_move(self, state: GameState, rng: Random) -> SearchResult:
        return SearchResult(move=self.move, reason="scripted")


# Kiem tra Minimax biet danh tam khi ban trong, an ngay va chan ngay
def test_minimax_15x15_tactics_and_opening():
    rules = Rules()
    agent = MinimaxAgent(depth=4, candidate_limit=10, prioritize_forks=True)
    rng = Random(7)

    empty_res = agent.choose_move(GameState.empty(rules), rng)
    assert empty_res.move == 112

    win_state = GameState.from_moves(rules, (108, 0, 109, 1, 110, 2, 111, 3))
    win_res = agent.choose_move(win_state, rng)
    assert win_res.move in (107, 112)
    assert win_res.reason == "win"

    block_state = GameState.from_moves(rules, (0, 60, 1, 80, 3, 101, 4))
    block_res = agent.choose_move(block_state, rng)
    assert block_res.move == 2
    assert block_res.reason == "block"


# Kiem tra GuardedAgent cuu thua, chot thang va chan nuoc tu sat
def test_guarded_agent_takes_win_blocks_and_filters_blunders():
    rules = Rules()
    rng = Random(7)

    win_state = GameState.from_moves(rules, (108, 0, 109, 1, 110, 2, 111, 3))
    guarded = GuardedAgent(_ScriptedAgent(move=224))
    assert guarded.choose_move(win_state, rng).move in (107, 112)

    block_state = GameState.from_moves(rules, (0, 60, 1, 80, 3, 101, 4))
    assert guarded.choose_move(block_state, rng).move == 2

    blunder_guard = GuardedAgent(
        _ScriptedAgent(move=224), check_block=False, filter_blunders=True
    )
    safe_res = blunder_guard.choose_move(block_state, rng)
    assert safe_res.move == 2
    assert safe_res.reason == "guard_safe"
