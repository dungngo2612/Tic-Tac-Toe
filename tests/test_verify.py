import json
from pathlib import Path

from tictactoe.cli import coordinate, parse_coordinate, render_board
from tictactoe.config import load_verify_config
from tictactoe.experiments.verify import run
from tictactoe.game.rules import Rules
from tictactoe.game.state import GameState


# Kiem tra doc cau hinh tu file verify_3x3.toml
def test_load_verify_config_defaults_and_file():
    cfg = load_verify_config(Path("configs/verify_3x3.toml"))
    assert cfg.size == 3
    assert cfg.win_length == 3
    assert cfg.minimax_depth >= 9


# Kiem tra doi qua lai toa do CLI va ve ban co
def test_cli_coordinate_roundtrip_and_render():
    assert coordinate(112, 15) == "H8"
    assert parse_coordinate("H8", 15) == 112
    assert parse_coordinate("7 7", 15) == 112
    assert coordinate(0, 15) == "A1"
    assert parse_coordinate("O15", 15) == 224

    board_text = render_board(GameState.from_moves(Rules(), (112, 113)))
    assert "X" in board_text and "O" in board_text


# Kiem tra chay verify.run() tao bao cao JSON dat chuan
def test_verify_15x15_produces_passing_report(tmp_path):
    output = tmp_path / "verify_3x3.json"
    summary = run(output=output, config=Path("configs/verify_3x3.toml"))
    assert output.exists()
    loaded = json.loads(output.read_text(encoding="utf-8"))
    assert loaded["passed"] is True
    assert loaded["rules"] == {"size": 3, "win_length": 3}
    assert summary["self_play"]["result"] == "draw"
    assert summary["vs_guarded"]["losses"] == 0
    assert summary["vs_random"]["losses"] == 0
