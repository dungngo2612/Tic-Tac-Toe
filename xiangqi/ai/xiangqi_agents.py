"""
Search agents for Xiangqi: Minimax + Alpha-Beta, MCTS + UCT.
"""
import math
from random import Random
from typing import List, NamedTuple, Optional

from game.xiangqi_state import Move, Side, XiangqiState


class SearchResult(NamedTuple):
    move: Move
    value: float
    iterations: int = 1
    nodes: int = 1


class XiangqiMinimaxAgent:
    """Minimax with Alpha-Beta pruning for Xiangqi."""

    def __init__(self, depth: int = 2):
        self.depth = depth
        self.evaluated_nodes = 0

    def select_move(self, state: XiangqiState, rng: Random) -> SearchResult:
        """Select the best move using Minimax."""
        self.evaluated_nodes = 0
        legal_moves = state.get_legal_moves()

        if not legal_moves:
            raise ValueError("Khong co nuoc hop le")

        if len(legal_moves) == 1:
            return SearchResult(legal_moves[0], 0.0)

        best_move = legal_moves[0]
        best_value = float("-inf") if state.turn == Side.RED else float("inf")

        for move in legal_moves:
            next_state = state.apply_move(move)
            value = self._minimax(
                next_state,
                self.depth - 1,
                float("-inf"),
                float("inf"),
                state.turn == Side.RED,
            )

            if state.turn == Side.RED and value > best_value:
                best_value = value
                best_move = move
            elif state.turn == Side.BLACK and value < best_value:
                best_value = value
                best_move = move

        return SearchResult(best_move, best_value, nodes=self.evaluated_nodes)

    def _minimax(
        self,
        state: XiangqiState,
        depth: int,
        alpha: float,
        beta: float,
        is_maximizing: bool,
    ) -> float:
        """Minimax search with Alpha-Beta pruning."""
        self.evaluated_nodes += 1

        if depth == 0 or state.is_terminal():
            return state.evaluate()

        legal_moves = state.get_legal_moves()
        if not legal_moves:
            return state.evaluate()

        if is_maximizing:
            value = float("-inf")
            for move in legal_moves:
                child_state = state.apply_move(move)
                child_value = self._minimax(child_state, depth - 1, alpha, beta, False)
                value = max(value, child_value)
                alpha = max(alpha, value)
                if beta <= alpha:
                    break
            return value

        value = float("inf")
        for move in legal_moves:
            child_state = state.apply_move(move)
            child_value = self._minimax(child_state, depth - 1, alpha, beta, True)
            value = min(value, child_value)
            beta = min(beta, value)
            if beta <= alpha:
                break
        return value


class XiangqiMCTSAgent:
    """MCTS with UCT for Xiangqi."""

    def __init__(self, iterations: int = 100, exploration: float = 1.4):
        self.iterations = iterations
        self.exploration = exploration

    def select_move(self, state: XiangqiState, rng: Random) -> SearchResult:
        """Select the best move using MCTS."""
        legal_moves = state.get_legal_moves()

        if not legal_moves:
            raise ValueError("Khong co nuoc hop le")

        if len(legal_moves) == 1:
            return SearchResult(legal_moves[0], 0.0)

        root = MCTSNode(state, None)

        for _ in range(self.iterations):
            node = root.select_child(self.exploration)
            value = self._rollout(node.state, rng)
            node.backpropagate(value)

        best_node = max(root.children, key=lambda n: n.visits)

        return SearchResult(
            best_node.move,
            best_node.mean_value,
            iterations=self.iterations,
            nodes=len(root.children),
        )

    def _rollout(self, state: XiangqiState, rng: Random) -> float:
        """Run a random rollout from the given state (up to 10 steps)."""
        steps = 0
        max_steps = 10

        while not state.is_terminal() and steps < max_steps:
            legal_moves = state.get_legal_moves()
            if not legal_moves:
                break
            move = rng.choice(legal_moves)
            state = state.apply_move(move)
            steps += 1

        return rng.random()


class MCTSNode:
    """Node in the MCTS search tree."""

    def __init__(self, state: XiangqiState, move: Optional[Move]):
        self.state = state
        self.move = move
        self.visits = 0
        self.total_value = 0.0
        self.children: List["MCTSNode"] = []
        self.parent: Optional["MCTSNode"] = None
        self._expanded = False

    @property
    def mean_value(self) -> float:
        return self.total_value / self.visits if self.visits > 0 else 0.0

    def select_child(self, exploration: float) -> "MCTSNode":
        """Select a child node using UCB or expand unvisited children."""
        if not self._expanded:
            for move in self.state.get_legal_moves():
                child = MCTSNode(self.state.apply_move(move), move)
                child.parent = self
                self.children.append(child)
            self._expanded = True

        if not self.children:
            return self

        for child in self.children:
            if child.visits == 0:
                return child

        best_node = None
        best_ucb = float("-inf")

        for child in self.children:
            mean = child.mean_value
            explore_term = exploration * math.sqrt(math.log(self.visits) / child.visits)
            ucb = mean + explore_term

            if ucb > best_ucb:
                best_ucb = ucb
                best_node = child

        return best_node if best_node else self.children[0]

    def backpropagate(self, value: float) -> None:
        """Backpropagate rollout value up to the root."""
        node: Optional[MCTSNode] = self
        while node is not None:
            node.visits += 1
            node.total_value += value
            node = node.parent
