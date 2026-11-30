import pytest

from tictactoe.ai.minimax import MinimaxAgent
from tictactoe.game.match import play_match, play_series
from tictactoe.game.rules import Rules, geometry, winner, winning_window
from tictactoe.game.state import EMPTY, X, GameState


# Kiem tra hop le tham so Rules va ham doi toa do qua lai
def test_rules_validation_and_coordinates():
    rules = Rules()
    assert rules.size == 15
    assert rules.win_length == 5
    assert rules.cell_count == 225
    assert rules.center == 112
    assert rules.index(7, 7) == 112
    assert rules.coords(112) == (7, 7)
    assert rules.in_bounds(0, 0)
    assert not rules.in_bounds(15, 0)

    with pytest.raises(ValueError):
        Rules(size=2, win_length=2)
    with pytest.raises(ValueError):
        Rules(size=4, win_length=5)
    with pytest.raises(ValueError):
        rules.index(15, 0)
    with pytest.raises(ValueError):
        rules.coords(225)


# Kiem tra so duong thang, o lan can va thu tu tam trong geometry
def test_geometry_windows_counts_and_neighbors():
    geom_15 = geometry(Rules())
    assert len(geom_15.windows) == 572
    assert all(len(w) == 5 for w in geom_15.windows)
    assert len(geom_15.neighbors_1[112]) == 8
    assert len(geom_15.neighbors_2[112]) == 24
    assert geom_15.center_order[0] == 112


# Kiem tra phai du 5 quan lien tiep moi tinh thang
def test_winning_window_requires_five_in_a_row():
    rules = Rules()
    four_in_a_row = GameState.from_moves(rules, (108, 0, 109, 1, 110, 2, 111))
    assert four_in_a_row.outcome is None
    assert winner(four_in_a_row.board, rules, last_move=111) == EMPTY

    five_in_a_row = GameState.from_moves(rules, (108, 0, 109, 1, 110, 2, 111, 3, 112))
    assert five_in_a_row.outcome == X
    assert winner(five_in_a_row.board, rules, last_move=112) == X
    assert winning_window(five_in_a_row.board, rules, last_move=112) == (
        108,
        109,
        110,
        111,
        112,
    )


# Kiem tra chay 1 van va 1 chuoi van giua hai MinimaxAgent
def test_play_match_and_play_series():
    rules = Rules()
    agent = MinimaxAgent(depth=2, candidate_limit=8)
    state, searches = play_match(rules, agent, agent, seed=7)
    assert state.outcome is not None
    assert len(searches) == state.ply

    summary = play_series(rules, agent, agent, games=2, seed=7)
    assert summary.games == 2
    assert summary.x_wins + summary.o_wins + summary.draws == 2
