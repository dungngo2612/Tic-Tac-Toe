from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

DIRECTIONS: tuple[tuple[int, int], ...] = ((0, 1), (1, 0), (1, 1), (1, -1))


@dataclass(frozen=True)
class Rules:
    size: int = 15
    win_length: int = 5

    # Kiem tra kich thuoc ban co va so quan thang hop le
    def __post_init__(self) -> None:
        if self.size < 3:
            raise ValueError("Kich thuoc ban co phai tu 3 tro len.")
        if not 3 <= self.win_length <= self.size:
            raise ValueError("So quan thang phai nam trong khoang tu 3 den kich thuoc ban co.")

    # Tra ve tong so o tren ban co
    @property
    def cell_count(self) -> int:
        return self.size * self.size

    # Tra ve chi so o trung tam ban co
    @property
    def center(self) -> int:
        mid = self.size // 2
        return mid * self.size + mid

    # Doi toa do (row, col) thanh chi so o phang
    def index(self, row: int, col: int) -> int:
        if not self.in_bounds(row, col):
            raise ValueError(f"Toa do ngoai ban co: ({row}, {col})")
        return row * self.size + col

    # Doi chi so o phang thanh toa do (row, col)
    def coords(self, cell: int) -> tuple[int, int]:
        if not 0 <= cell < self.cell_count:
            raise ValueError(f"Chi so o ngoai ban co: {cell}")
        return divmod(cell, self.size)

    # Kiem tra (row, col) co nam trong ban co khong
    def in_bounds(self, row: int, col: int) -> bool:
        return 0 <= row < self.size and 0 <= col < self.size


@dataclass(frozen=True)
class BoardGeometry:
    rules: Rules
    windows: tuple[tuple[int, ...], ...]
    windows_by_cell: tuple[tuple[int, ...], ...]
    neighbors_1: tuple[tuple[int, ...], ...]
    neighbors_2: tuple[tuple[int, ...], ...]
    center_order: tuple[int, ...]


# Tinh danh sach o lan can trong ban kinh radius cho tung o
def _ring_neighbors(rules: Rules, radius: int) -> tuple[tuple[int, ...], ...]:
    size = rules.size
    table: list[tuple[int, ...]] = []
    for cell in range(rules.cell_count):
        row, col = divmod(cell, size)
        nearby: list[int] = []
        for dr in range(-radius, radius + 1):
            for dc in range(-radius, radius + 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = row + dr, col + dc
                if 0 <= nr < size and 0 <= nc < size:
                    nearby.append(nr * size + nc)
        table.append(tuple(nearby))
    return tuple(table)


# Tao va cache hinh hoc ban co (cac duong thang, lan can, thu tu tam)
@lru_cache(maxsize=16)
def geometry(rules: Rules) -> BoardGeometry:
    size = rules.size
    length = rules.win_length
    windows: list[tuple[int, ...]] = []
    by_cell: list[list[int]] = [[] for _ in range(rules.cell_count)]

    for row in range(size):
        for col in range(size):
            for dr, dc in DIRECTIONS:
                end_row = row + dr * (length - 1)
                end_col = col + dc * (length - 1)
                if not (0 <= end_row < size and 0 <= end_col < size):
                    continue
                window = tuple(
                    (row + dr * step) * size + (col + dc * step)
                    for step in range(length)
                )
                window_id = len(windows)
                windows.append(window)
                for cell in window:
                    by_cell[cell].append(window_id)

    mid = (size - 1) / 2.0
    center_order = tuple(
        sorted(
            range(rules.cell_count),
            key=lambda c: ((c // size - mid) ** 2 + (c % size - mid) ** 2, c),
        )
    )
    return BoardGeometry(
        rules=rules,
        windows=tuple(windows),
        windows_by_cell=tuple(tuple(ids) for ids in by_cell),
        neighbors_1=_ring_neighbors(rules, 1),
        neighbors_2=_ring_neighbors(rules, 2),
        center_order=center_order,
    )


# Tim day o da du quan thang cua mot ben (neu co)
def winning_window(
    board: Sequence[int], rules: Rules, last_move: int | None = None
) -> tuple[int, ...] | None:
    geom = geometry(rules)
    window_ids = (
        geom.windows_by_cell[last_move]
        if last_move is not None
        else range(len(geom.windows))
    )
    for wid in window_ids:
        window = geom.windows[wid]
        first = board[window[0]]
        if first != 0 and all(board[cell] == first for cell in window[1:]):
            return window
    return None


# Tra ve ben thang (X/O) hoac 0 neu chua ai thang
def winner(board: Sequence[int], rules: Rules, last_move: int | None = None) -> int:
    line = winning_window(board, rules, last_move=last_move)
    return board[line[0]] if line is not None else 0
