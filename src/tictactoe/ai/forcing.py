"""Time-limited Negamax with Alpha-Beta and extensions for forcing moves."""

from dataclasses import dataclass
from time import perf_counter

from ..game.state import EMPTY, GameState
from .agent import SearchResult
from .evaluation import HEURISTIC_LIMIT, WIN_SCORE, _pattern, positional_score
from .tactics import ThreatIndex, nearby_moves

_BOUND = WIN_SCORE + 1


class _DeadlineReached(Exception):
    pass


@dataclass(frozen=True, slots=True)
class _Entry:
    depth: int
    value: int
    bound: str
    move: int


class _SearchThreats(ThreatIndex):
    """Reuse the same evaluation weights while updating only affected windows."""

    def __init__(self, state: GameState):
        self.points = 0
        super().__init__(state.rules, state.board)

    def _window_points(self, indices: tuple[int, ...]) -> int:
        return sum(_pattern(tuple(self.board[cell] for cell in self.lines.windows[index]))[0] for index in indices)

    def _change(self, move: int, player: int, delta: int) -> None:
        indices = self.lines.through[move]
        before = self._window_points(indices)
        super()._change(move, player, delta)
        self.points += self._window_points(indices) - before

    def evaluate(self, player: int) -> int:
        return positional_score(self.points, player if self.wins[player] else EMPTY, player)


def _ordered_candidates(
    state: GameState, threats: ThreatIndex, radius: int, limit: int,
) -> list[int]:
    player = state.turn
    attack, defense = threats.pressure[player], threats.pressure[-player]
    attack_weights = tuple(5 ** count for count in range(state.rules.connect))
    defense_weights = tuple(4 ** count for count in range(state.rules.connect))
    candidates = set(nearby_moves(state, radius)) | attack.keys() | defense.keys()
    required_defenses: dict[int, int] = {}
    for move, count in defense.items():
        if count < 2:
            continue
        targets = threats.threat_targets(move, -player)
        if len(targets) >= 2:
            # Occupying the fork square always prevents it. With exactly two
            # endpoints, occupying either one also removes the double threat.
            for reply in ({move} | targets if len(targets) == 2 else {move}):
                required_defenses[reply] = required_defenses.get(reply, 0) + 1
    candidates.update(required_defenses)

    def rank(move: int) -> tuple[int, int, int, int, int]:
        fork = attack.get(move, 0) >= 2 and len(threats.threat_targets(move, player)) >= 2
        own_counts, opposing_counts = threats.counts[player], threats.counts[-player]
        score = sum(
            (attack_weights[own_counts[index]] if not opposing_counts[index] else 0)
            + (defense_weights[opposing_counts[index]] if not own_counts[index] else 0)
            for index in threats.lines.through[move]
        )
        row, col = divmod(move, state.rules.size)
        center = state.rules.size - 1
        return -int(fork), -required_defenses.get(move, 0), -score, abs(2 * row - center) + abs(2 * col - center), move

    ordered = sorted(candidates, key=rank)
    if not limit:
        return ordered
    # Keep the tactical defenses even when the positional list is capped.
    return [move for index, move in enumerate(ordered) if index < limit or move in required_defenses]


def choose_tactical_move(
    state: GameState, *, depth: int, radius: int, candidate_limit: int,
    seconds: float, forcing_plies: int,
) -> SearchResult:
    started = perf_counter()
    deadline = started + seconds
    threats = _SearchThreats(state)
    nodes, cutoffs = 1, 0

    wins = threats.wins[state.turn]
    if wins:
        return SearchResult(min(wins), perf_counter() - started, nodes, score=WIN_SCORE - state.ply - 1, reason="win")
    blocks = threats.wins[-state.turn]
    if len(blocks) > 1:
        return SearchResult(
            min(blocks), perf_counter() - started, nodes,
            score=-WIN_SCORE + state.ply + 2, reason="forced_loss",
        )
    if blocks:
        return SearchResult(min(blocks), perf_counter() - started, nodes, reason="block")

    root_moves = _ordered_candidates(state, threats, radius, candidate_limit)
    table: dict[tuple[int, ...], _Entry] = {}

    def check_deadline() -> None:
        if perf_counter() >= deadline:
            raise _DeadlineReached

    def search(current: GameState, remaining: int, extension: int, alpha: int, beta: int) -> int:
        nonlocal nodes, cutoffs
        check_deadline()
        nodes += 1
        if current.outcome is not None:
            return 0 if current.outcome == EMPTY else -WIN_SCORE + current.ply
        player = current.turn
        if threats.wins[player]:
            return WIN_SCORE - current.ply - 1
        replies = threats.wins[-player]
        if len(replies) > 1:
            return -WIN_SCORE + current.ply + 2

        original_alpha = alpha
        best, best_move = -_BOUND, -1
        if remaining:
            entry = table.get(current.board)
            if entry and entry.depth >= remaining:
                if entry.bound == "exact" or (entry.bound == "lower" and entry.value >= beta) or (
                    entry.bound == "upper" and entry.value <= alpha
                ):
                    return entry.value
            candidates = list(replies) if replies else _ordered_candidates(current, threats, radius, candidate_limit)
            if entry and entry.move in candidates:
                candidates.remove(entry.move)
                candidates.insert(0, entry.move)
        elif not extension:
            return threats.evaluate(player)
        elif replies:
            candidates = list(replies)
        else:
            # At a quiet node, search only attacks that give the opponent a
            # compulsory reply. Static evaluation accounts for ordinary moves.
            best = threats.evaluate(player)
            if best >= beta:
                return best
            alpha = max(alpha, best)
            candidates = sorted(
                threats.pressure[player],
                key=lambda move: (-threats.pressure[player][move], move),
            )

        next_depth = max(0, remaining - 1)
        next_extension = extension if remaining else extension - 1
        for index, move in enumerate(candidates):
            child = current.apply_move(move)
            threats.place(move, player)
            try:
                value = -search(child, next_depth, next_extension, -beta, -alpha)
            finally:
                threats.remove(move)
            if value > best:
                best, best_move = value, move
            alpha = max(alpha, best)
            if alpha >= beta:
                cutoffs += int(index + 1 < len(candidates))
                break
        if remaining:
            bound = "upper" if best <= original_alpha else "lower" if best >= beta else "exact"
            table[current.board] = _Entry(remaining, best, bound, best_move)
        return best

    selected = root_moves[0]
    selected_score = None
    completed_depth = 0
    timed_out = False
    try:
        for current_depth in range(1, min(depth, state.remaining) + 1):
            best_move, best_score = selected, -_BOUND
            root_moves.remove(selected)
            root_moves.insert(0, selected)
            for move in root_moves:
                check_deadline()
                child = state.apply_move(move)
                threats.place(move, state.turn)
                try:
                    value = -search(child, current_depth - 1, forcing_plies, -_BOUND, -best_score)
                finally:
                    threats.remove(move)
                if value > best_score:
                    best_move, best_score = move, value
            check_deadline()
            selected, selected_score, completed_depth = best_move, best_score, current_depth
            # One nominal ply plus the forcing extension establishes an exact
            # win when every reply along the line was compulsory.
            if current_depth == 1 and best_score > HEURISTIC_LIMIT:
                break
    except _DeadlineReached:
        timed_out = True
    return SearchResult(
        selected, perf_counter() - started, nodes, cutoffs, score=selected_score,
        completed_depth=completed_depth, timed_out=timed_out,
    )
