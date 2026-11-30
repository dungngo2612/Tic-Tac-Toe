"""Standard Xiangqi rules and a bounded alpha-beta opponent for the web game."""
from dataclasses import dataclass
from random import Random
from time import monotonic

VALUES = {'K': 100000, 'R': 900, 'C': 450, 'H': 400, 'E': 200, 'A': 200, 'P': 100}
MATE = 1_000_000
Move = tuple[int, int]


def side(piece):
    return (1 if piece.isupper() else -1) if piece else 0


@dataclass(frozen=True)
class Position:
    board: tuple[str, ...]
    turn: int = 1

    @classmethod
    def initial(cls):
        rows = ['rheakaehr', '.........', '.c.....c.', 'p.p.p.p.p', '.........',
                '.........', 'P.P.P.P.P', '.C.....C.', '.........', 'RHEAKAEHR']
        return cls(tuple('' if p == '.' else p for p in ''.join(rows)))

    def apply(self, move):
        start, end = move
        board = list(self.board)
        board[end], board[start] = board[start], ''
        return Position(tuple(board), -self.turn)

    def pseudo(self, start):
        piece = self.board[start]
        if not piece:
            return
        team, kind = side(piece), piece.upper()
        row, col = divmod(start, 9)

        def target(r, c):
            return 0 <= r < 10 and 0 <= c < 9 and side(self.board[r * 9 + c]) != team

        def palace(r, c):
            return 3 <= c <= 5 and (7 <= r <= 9 if team == 1 else 0 <= r <= 2)

        if kind in ('R', 'C'):
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                r, c, screen = row + dr, col + dc, False
                while 0 <= r < 10 and 0 <= c < 9:
                    end = r * 9 + c
                    occupant = self.board[end]
                    if kind == 'R':
                        if side(occupant) != team:
                            yield start, end
                        if occupant:
                            break
                    elif not screen:
                        if occupant:
                            screen = True
                        else:
                            yield start, end
                    elif occupant:
                        if side(occupant) != team:
                            yield start, end
                        break
                    r, c = r + dr, c + dc
        elif kind == 'H':
            for dr, dc in ((2, 1), (2, -1), (-2, 1), (-2, -1), (1, 2), (-1, 2), (1, -2), (-1, -2)):
                leg_r = row + (dr // 2 if abs(dr) == 2 else 0)
                leg_c = col + (dc // 2 if abs(dc) == 2 else 0)
                if target(row + dr, col + dc) and not self.board[leg_r * 9 + leg_c]:
                    yield start, (row + dr) * 9 + col + dc
        elif kind == 'E':
            for dr, dc in ((2, 2), (2, -2), (-2, 2), (-2, -2)):
                r, c = row + dr, col + dc
                if target(r, c) and (r >= 5 if team == 1 else r <= 4):
                    if not self.board[(row + dr // 2) * 9 + col + dc // 2]:
                        yield start, r * 9 + c
        elif kind in ('A', 'K'):
            offsets = ((1, 1), (1, -1), (-1, 1), (-1, -1)) if kind == 'A' else ((1, 0), (-1, 0), (0, 1), (0, -1))
            for dr, dc in offsets:
                r, c = row + dr, col + dc
                if target(r, c) and palace(r, c):
                    yield start, r * 9 + c
            if kind == 'K':
                for dr in (-1, 1):
                    r = row + dr
                    while 0 <= r < 10:
                        end = r * 9 + col
                        if self.board[end]:
                            if self.board[end] == ('k' if team == 1 else 'K'):
                                yield start, end
                            break
                        r += dr
        elif kind == 'P':
            offsets = [(-team, 0)]
            if row <= 4 if team == 1 else row >= 5:
                offsets += [(0, 1), (0, -1)]
            for dr, dc in offsets:
                if target(row + dr, col + dc):
                    yield start, (row + dr) * 9 + col + dc

    def attacked(self, square, attacker):
        """Test attacks directly; generating every enemy move here dominated search time."""
        row, col = divmod(square, 9)
        board = self.board
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            r, c, screen = row + dr, col + dc, False
            while 0 <= r < 10 and 0 <= c < 9:
                piece = board[r * 9 + c]
                if piece:
                    if side(piece) == attacker:
                        kind = piece.upper()
                        if not screen and (kind == 'R' or (kind == 'K' and dc == 0)):
                            return True
                        if screen and kind == 'C':
                            return True
                    if screen:
                        break
                    screen = True
                r, c = r + dr, c + dc
        for dr, dc in ((2, 1), (2, -1), (-2, 1), (-2, -1), (1, 2), (-1, 2), (1, -2), (-1, -2)):
            r, c = row + dr, col + dc
            if 0 <= r < 10 and 0 <= c < 9 and board[r * 9 + c] == ('H' if attacker == 1 else 'h'):
                leg_r = r - (dr // 2 if abs(dr) == 2 else 0)
                leg_c = c - (dc // 2 if abs(dc) == 2 else 0)
                if not board[leg_r * 9 + leg_c]:
                    return True
        pawn = 'P' if attacker == 1 else 'p'
        r = row + attacker
        if 0 <= r < 10 and board[r * 9 + col] == pawn:
            return True
        if row <= 4 if attacker == 1 else row >= 5:
            for c in (col - 1, col + 1):
                if 0 <= c < 9 and board[row * 9 + c] == pawn:
                    return True
        # Advisors/elephants cannot normally reach the opposing king, but these
        # attacks matter when evaluating whether other pieces are defended.
        for dr, dc in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            r, c = row + dr, col + dc
            if 0 <= r < 10 and 0 <= c < 9:
                if board[r * 9 + c] == ('A' if attacker == 1 else 'a'):
                    if 3 <= col <= 5 and (7 <= row <= 9 if attacker == 1 else 0 <= row <= 2):
                        return True
            r, c = row + 2 * dr, col + 2 * dc
            if 0 <= r < 10 and 0 <= c < 9:
                if board[r * 9 + c] == ('E' if attacker == 1 else 'e'):
                    if (row >= 5 if attacker == 1 else row <= 4) and not board[(row + dr) * 9 + col + dc]:
                        return True
        # A king may also attack one square horizontally inside its palace.
        if 3 <= col <= 5 and (7 <= row <= 9 if attacker == 1 else 0 <= row <= 2):
            for c in (col - 1, col + 1):
                if 0 <= c < 9 and board[row * 9 + c] == ('K' if attacker == 1 else 'k'):
                    return True
        return False

    def checked(self, team=None):
        team = self.turn if team is None else team
        king = 'K' if team == 1 else 'k'
        if king not in self.board:
            return True
        return self.attacked(self.board.index(king), -team)

    def iter_legal(self, captures_only=False):
        for start, piece in enumerate(self.board):
            if side(piece) == self.turn:
                for move in self.pseudo(start):
                    if captures_only and not self.board[move[1]]:
                        continue
                    if not self.apply(move).checked(self.turn):
                        yield move

    def legal(self):
        return list(self.iter_legal())

    def score(self):
        total = 0
        for square, piece in enumerate(self.board):
            if not piece:
                continue
            team, kind = side(piece), piece.upper()
            row, col = divmod(square, 9)
            bonus = 0
            if kind == 'P':
                progress = 9 - row if team == 1 else row
                bonus = progress * 8 + (45 if progress >= 5 else 0)
            progress = 9 - row if team == 1 else row
            center = 4 - abs(col - 4)
            if kind == 'H':
                bonus += center * 12 + min(progress, 5) * 8
                # A horse on the back rank should develop rather than shuffle.
                if progress == 0:
                    bonus -= 25
            elif kind == 'C':
                bonus += center * 6 + (12 if 2 <= progress <= 6 else 0)
            elif kind == 'R':
                bonus += center * 3 + min(progress, 6) * 5
            elif kind in ('A', 'E'):
                bonus += 8 if progress <= 2 else 0
            total += team * (VALUES[kind] + bonus)
        return total * self.turn


@dataclass
class SearchInfo:
    depth: int = 0
    nodes: int = 0
    qnodes: int = 0
    score: int = 0
    elapsed: float = 0


def choose_move(position, difficulty='medium', *, seconds=None, max_depth=None, info=None):
    """Iterative alpha-beta with tactical extensions and a per-move time budget.

    Optional controls make tactical regression tests reproducible at fixed depth.
    Only fully completed iterations replace the selected move.
    """
    moves = position.legal()
    if not moves:
        raise ValueError('Không còn nước hợp lệ.')
    if difficulty == 'easy':
        return Random().choice(moves)
    started = monotonic()
    deadline = started + (seconds if seconds is not None else (3.0 if difficulty == 'hard' else .8))
    depth_limit = max_depth if max_depth is not None else (8 if difficulty == 'hard' else 4)
    info = info if info is not None else SearchInfo()
    table, killers, history = {}, {}, {}
    path = set()

    def ordered(state, options, preferred=None, ply=0):
        def rank(move):
            if move == preferred:
                return 10_000_000
            victim = state.board[move[1]]
            if victim:
                return 1_000_000 + VALUES[victim.upper()] * 16 - VALUES[state.board[move[0]].upper()]
            if move in killers.get(ply, ()):
                return 900_000
            return history.get((state.turn, move), 0)
        return sorted(options, key=rank, reverse=True)

    def check_time():
        if monotonic() >= deadline:
            raise TimeoutError

    def quiet(state, alpha, beta, ply, remaining=8):
        check_time()
        info.qnodes += 1
        if ('K' if state.turn == 1 else 'k') not in state.board:
            return -MATE + ply
        key = (state.board, state.turn)
        if key in path:
            return 0
        in_check = state.checked()
        options = state.legal() if in_check else list(state.iter_legal(captures_only=True))
        if not options and (in_check or next(state.iter_legal(), None) is None):
            return -MATE + ply
        stand = state.score()
        if not in_check:
            if stand >= beta:
                return stand
            alpha = max(alpha, stand)
            if remaining <= 0:
                return stand
        elif remaining <= -4:
            # Never stand pat while checked: examine at least one legal evasion.
            return max(-state.apply(move).score() for move in options)
        path.add(key)
        try:
            for move in ordered(state, options, ply=ply):
                value = -quiet(state.apply(move), -beta, -alpha, ply + 1, remaining - 1)
                if value >= beta:
                    return value
                alpha = max(alpha, value)
            return alpha
        finally:
            path.remove(key)

    def to_table(value, ply):
        return value + ply if value > MATE - 1000 else value - ply if value < -MATE + 1000 else value

    def from_table(value, ply):
        return value - ply if value > MATE - 1000 else value + ply if value < -MATE + 1000 else value

    def search(state, depth, alpha, beta, ply):
        check_time()
        info.nodes += 1
        if depth <= 0:
            return quiet(state, alpha, beta, ply)
        key = (state.board, state.turn)
        if key in path:
            return 0
        old_alpha = alpha
        entry = table.get(key)
        preferred = entry[3] if entry else None
        if entry and entry[0] >= depth:
            value = from_table(entry[1], ply)
            if entry[2] == 'exact' or (entry[2] == 'lower' and value >= beta) or (entry[2] == 'upper' and value <= alpha):
                return value
        options = state.legal()
        if not options:
            return -MATE + ply
        best_value, best_move = -MATE, None
        path.add(key)
        try:
            for move in ordered(state, options, preferred, ply):
                value = -search(state.apply(move), depth - 1, -beta, -alpha, ply + 1)
                if value > best_value:
                    best_value, best_move = value, move
                alpha = max(alpha, value)
                if alpha >= beta:
                    if not state.board[move[1]]:
                        killers[ply] = [move] + [m for m in killers.get(ply, []) if m != move][:1]
                        history[(state.turn, move)] = history.get((state.turn, move), 0) + depth * depth
                    break
        finally:
            path.remove(key)
        bound = 'upper' if best_value <= old_alpha else 'lower' if best_value >= beta else 'exact'
        table[key] = (depth, to_table(best_value, ply), bound, best_move)
        return best_value

    # A positional fallback instead of the first arbitrary legal move if the
    # time budget expires before the first full search iteration completes.
    best = max(moves, key=lambda move: -position.apply(move).score())
    for depth in range(1, depth_limit + 1):
        candidate, value, alpha = best, -MATE, -MATE
        path.add((position.board, position.turn))
        try:
            for move in ordered(position, moves, best):
                score = -search(position.apply(move), depth - 1, -MATE, -alpha, 1)
                if score > value:
                    candidate, value = move, score
                alpha = max(alpha, score)
        except TimeoutError:
            break
        finally:
            path.clear()
        best = candidate
        info.depth, info.score = depth, value
        if value >= MATE - 1000:
            break
    info.elapsed = monotonic() - started
    return best
