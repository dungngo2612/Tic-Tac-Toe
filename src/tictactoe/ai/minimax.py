from dataclasses import dataclass
from random import Random
from time import perf_counter

from ..game.rules import geometry
from ..game.state import EMPTY, GameState
from .evaluation import WIN_SCORE, evaluate

try:
    from .agent import SearchResult
except ImportError:

    @dataclass(frozen=True)
    class SearchResult:
        move: int
        score: int = 0
        nodes: int = 0
        elapsed: float = 0.0
        completed_depth: int = 0
        timed_out: bool = False
        reason: str | None = None


_EXACT = 0
_LOWER = 1
_UPPER = 2


class _SearchTimeout(Exception):
    pass


# Tim cac o ma player chi can danh them 1 nuoc la thang ngay
def immediate_winning_moves(state: GameState, player: int) -> list[int]:
    geom = geometry(state.rules)
    board = state.board
    wins: list[int] = []
    seen: set[int] = set()
    for window in geom.windows:
        empty_cell = -1
        empty_count = 0
        blocked = False
        for cell in window:
            mark = board[cell]
            if mark == EMPTY:
                empty_cell = cell
                empty_count += 1
                if empty_count > 1:
                    blocked = True
                    break
            elif mark != player:
                blocked = True
                break
        if not blocked and empty_count == 1 and empty_cell not in seen:
            seen.add(empty_cell)
            wins.append(empty_cell)
    return wins


# Cham diem nhanh do nguy hiem/tan cong cua mot o de sap xep nuoc di
def _move_tactical_score(
    state: GameState, cell: int, player: int, *, prioritize_forks: bool
) -> int:
    geom = geometry(state.rules)
    board = state.board
    opponent = -player
    attack = 0
    defense = 0
    attack_threats = 0
    defense_threats = 0
    win_len = state.rules.win_length

    for wid in geom.windows_by_cell[cell]:
        mine = 0
        theirs = 0
        for sq in geom.windows[wid]:
            mark = board[sq]
            if mark == player:
                mine += 1
            elif mark == opponent:
                theirs += 1
        if theirs == 0:
            attack += 1 << (mine * 2)
            if mine >= win_len - 2:
                attack_threats += 1
        if mine == 0:
            defense += 1 << (theirs * 2)
            if theirs >= win_len - 2:
                defense_threats += 1

    score = attack * 2 + defense
    if prioritize_forks:
        if attack_threats >= 2:
            score += 4096 * attack_threats
        if defense_threats >= 2:
            score += 2048 * defense_threats
    return score


# Loc va sap xep cac o ung vien theo thu tu uu tien cho Alpha-Beta
def ordered_candidates(
    state: GameState,
    *,
    candidate_limit: int,
    prioritize_forks: bool,
    preferred: int | None = None,
) -> list[int]:
    legal = state.legal_moves()
    if not legal:
        return []
    if state.ply == 0:
        center = state.rules.center
        return [center] if center in legal else [legal[0]]

    geom = geometry(state.rules)
    board = state.board
    player = state.turn

    own_wins = immediate_winning_moves(state, player)
    if own_wins:
        return [own_wins[0]]

    opp_blocks = immediate_winning_moves(state, -player)
    if opp_blocks:
        if preferred is not None and preferred in opp_blocks:
            return [preferred] + [m for m in opp_blocks if m != preferred]
        return opp_blocks

    if candidate_limit <= 0 or len(legal) <= candidate_limit:
        pool = list(legal)
    else:
        nearby: set[int] = set()
        for cell, mark in enumerate(board):
            if mark != EMPTY:
                for nb in geom.neighbors_2[cell]:
                    if board[nb] == EMPTY:
                        nearby.add(nb)
        pool = list(nearby) if nearby else list(legal)

    center_rank = {cell: idx for idx, cell in enumerate(geom.center_order)}
    scored = sorted(
        pool,
        key=lambda cell: (
            cell != preferred,
            -_move_tactical_score(state, cell, player, prioritize_forks=prioritize_forks),
            center_rank[cell],
        ),
    )
    if candidate_limit > 0 and len(scored) > candidate_limit:
        return scored[:candidate_limit]
    return scored


@dataclass
class MinimaxAgent:
    depth: int = 4
    candidate_limit: int = 12
    prioritize_forks: bool = True
    seconds: float | None = None

    # Chon nuoc di tot nhat bang Minimax/Alpha-Beta va iterative deepening
    def choose_move(self, state: GameState, rng: Random | None = None) -> SearchResult:
        if state.outcome is not None:
            raise ValueError("Khong the chon nuoc khi van dau da ket thuc.")
        started = perf_counter()
        deadline = started + self.seconds if self.seconds is not None else float("inf")
        rng = rng or Random(7)
        perspective = state.turn

        own_wins = immediate_winning_moves(state, perspective)
        if own_wins:
            return SearchResult(
                move=own_wins[0],
                score=WIN_SCORE - state.ply - 1,
                nodes=1,
                elapsed=perf_counter() - started,
                completed_depth=1,
                timed_out=False,
                reason="win",
            )

        opp_blocks = immediate_winning_moves(state, -perspective)
        if len(opp_blocks) == 1:
            return SearchResult(
                move=opp_blocks[0],
                score=evaluate(state.apply_move(opp_blocks[0]), perspective),
                nodes=1,
                elapsed=perf_counter() - started,
                completed_depth=1,
                timed_out=False,
                reason="block",
            )

        root_moves = ordered_candidates(
            state,
            candidate_limit=self.candidate_limit,
            prioritize_forks=self.prioritize_forks,
        )
        if not root_moves:
            raise ValueError("Khong con nuoc hop le.")
        if len(root_moves) == 1:
            return SearchResult(
                move=root_moves[0],
                score=evaluate(state.apply_move(root_moves[0]), perspective),
                nodes=1,
                elapsed=perf_counter() - started,
                completed_depth=1,
                timed_out=False,
                reason="forced_loss" if len(opp_blocks) > 1 else None,
            )

        nodes = 0
        table: dict[tuple[tuple[int, ...], int], tuple[int, int, int, int | None]] = {}

        # Tinh diem ket thuc van theo goc nhin cua perspective
        def terminal_score(cur: GameState) -> int:
            if cur.outcome == 0:
                return 0
            assert cur.outcome is not None
            sign = 1 if cur.outcome == perspective else -1
            return sign * (WIN_SCORE - cur.ply)

        # Tim kiem Minimax co cat tia Alpha-Beta va bang nho trang thai (TT)
        def alphabeta(
            cur: GameState,
            rem_depth: int,
            alpha: int,
            beta: int,
            maximizing: bool,
        ) -> int:
            nonlocal nodes
            nodes += 1
            if nodes & 1023 == 0 and perf_counter() >= deadline:
                raise _SearchTimeout

            if cur.outcome is not None:
                return terminal_score(cur)
            if rem_depth <= 0:
                return evaluate(cur, perspective)

            key = (cur.board, cur.turn)
            entry = table.get(key)
            tt_move: int | None = None
            orig_alpha = alpha
            orig_beta = beta
            if entry is not None:
                cached_depth, flag, cached_val, tt_move = entry
                if cached_depth >= rem_depth:
                    if flag == _EXACT:
                        return cached_val
                    if flag == _LOWER:
                        alpha = max(alpha, cached_val)
                    elif flag == _UPPER:
                        beta = min(beta, cached_val)
                    if alpha >= beta:
                        return cached_val

            candidates = ordered_candidates(
                cur,
                candidate_limit=self.candidate_limit,
                prioritize_forks=self.prioritize_forks,
                preferred=tt_move,
            )
            if not candidates:
                return evaluate(cur, perspective)

            best_move = candidates[0]
            if maximizing:
                best_val = -WIN_SCORE * 2
                for move in candidates:
                    val = alphabeta(
                        cur.apply_move(move), rem_depth - 1, alpha, beta, False
                    )
                    if val > best_val:
                        best_val = val
                        best_move = move
                    alpha = max(alpha, best_val)
                    if alpha >= beta:
                        break
            else:
                best_val = WIN_SCORE * 2
                for move in candidates:
                    val = alphabeta(
                        cur.apply_move(move), rem_depth - 1, alpha, beta, True
                    )
                    if val < best_val:
                        best_val = val
                        best_move = move
                    beta = min(beta, best_val)
                    if alpha >= beta:
                        break

            if best_val <= orig_alpha:
                flag = _UPPER
            elif best_val >= orig_beta:
                flag = _LOWER
            else:
                flag = _EXACT
            table[key] = (rem_depth, flag, best_val, best_move)
            return best_val

        best_move = root_moves[0]
        best_score = evaluate(state.apply_move(best_move), perspective)
        completed_depth = 0
        timed_out = False

        max_depth = max(1, self.depth)
        start_depth = 1 if self.seconds is not None else max_depth

        for target_depth in range(start_depth, max_depth + 1):
            if target_depth > 1 and perf_counter() >= deadline:
                timed_out = True
                break
            try:
                cur_best_score = -WIN_SCORE * 2
                cur_best_moves: list[int] = []
                alpha = -WIN_SCORE * 2
                beta = WIN_SCORE * 2
                ordered_root = (
                    [best_move] + [m for m in root_moves if m != best_move]
                    if completed_depth > 0
                    else root_moves
                )
                for move in ordered_root:
                    val = alphabeta(
                        state.apply_move(move), target_depth - 1, alpha, beta, False
                    )
                    if val > cur_best_score:
                        cur_best_score = val
                        cur_best_moves = [move]
                    elif val == cur_best_score:
                        cur_best_moves.append(move)
                    alpha = max(alpha, cur_best_score)

                best_move = (
                    cur_best_moves[0]
                    if len(cur_best_moves) == 1
                    else rng.choice(cur_best_moves)
                )
                best_score = cur_best_score
                completed_depth = target_depth
            except _SearchTimeout:
                timed_out = True
                break

        reason: str | None = None
        if len(opp_blocks) > 1:
            reason = "forced_loss"
        elif opp_blocks:
            reason = "block"

        return SearchResult(
            move=best_move,
            score=best_score,
            nodes=nodes,
            elapsed=perf_counter() - started,
            completed_depth=completed_depth,
            timed_out=timed_out,
            reason=reason,
        )
