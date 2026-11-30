"""Aggregate whole-game data and plot a line for each exploration coefficient."""

import csv
from collections import defaultdict
from pathlib import Path

from .benchmark import _write_csv


def summarize(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        grouped = defaultdict(list)
        for row in csv.DictReader(stream):
            key = tuple(row[field] for field in ("suite", "c", "iterations", "budget_seconds", "rollout"))
            grouped[key].append(row)

    summary = []
    for (suite, c, iterations, seconds, rollout), games in grouped.items():
        counts = {result: sum(game["result"] == result for game in games) for result in ("win", "draw", "loss")}
        mcts_moves = sum(int(game["mcts_moves"]) for game in games)
        opponent_moves = sum(int(game["opponent_moves"]) for game in games)
        rollouts = sum(int(game["mcts_rollouts"]) for game in games)
        summary.append({
            "suite": suite, "c": float(c), "iterations": int(iterations) if iterations else None,
            "budget_seconds": float(seconds) if seconds else None, "rollout": rollout,
            **counts, "games": len(games), "win_rate": counts["win"] / len(games),
            "mcts_mean_seconds_per_move": sum(float(game["mcts_seconds"]) for game in games) / max(1, mcts_moves),
            "opponent_mean_seconds_per_move": sum(float(game["opponent_seconds"]) for game in games) / max(1, opponent_moves),
            "rollouts": rollouts, "rollouts_per_move": rollouts / max(1, mcts_moves),
        })
    return summary


def make_plot(source: Path, output: Path) -> tuple[Path, Path]:
    try:
        from matplotlib import use
        use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.ticker import PercentFormatter
    except ImportError as error:
        raise RuntimeError("Cần matplotlib. Cài bằng pip install -e '.[plot]'.") from error

    summary = summarize(source)
    groups = defaultdict(list)
    for row in summary:
        if row["suite"] == "matrix":
            groups[row["c"]].append((row["iterations"], row["win_rate"]))
    if not groups:
        raise ValueError("CSV không có dữ liệu khảo sát c và iteration.")
    output.mkdir(parents=True, exist_ok=True)
    figure_path, table_path = output / "win_rate.png", output / "summary.csv"
    fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
    ticks = sorted({count for points in groups.values() for count, _ in points})
    for index, (exploration, points) in enumerate(sorted(groups.items())):
        iterations, rates = zip(*sorted(points))
        ax.plot(
            iterations, rates, label=f"c = {exploration:g}",
            marker=("o", "s", "^", "D")[index % 4],
            linestyle=("-", "--", "-.", ":")[index % 4],
            markersize=(11, 9, 7, 5)[index % 4],
            markerfacecolor="none", linewidth=1.4,
        )
    ax.set_xscale("log", base=2)
    ax.set_xticks(ticks, labels=[f"{count:,}" for count in ticks])
    ax.set(xlabel="Iteration mỗi nước", ylabel="Tỷ lệ thắng", ylim=(-0.05, 1.05), title="Tỷ lệ thắng của MCTS theo ngân sách tìm kiếm")
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(alpha=0.25)
    ax.legend()
    if len(groups) > 1 and len({tuple(sorted(points)) for points in groups.values()}) == 1:
        ax.text(0.03, 0.12, "Các đường trùng nhau", transform=ax.transAxes, color="#4c5660")
    fig.savefig(figure_path, dpi=160)
    plt.close(fig)
    _write_csv(table_path, summary)
    return figure_path, table_path
