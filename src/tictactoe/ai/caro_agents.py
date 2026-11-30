"""
Minimax and MCTS agents adapted for simple Caro.
"""
from random import Random
from typing import List, Optional, NamedTuple
from tictactoe.game.caro_simple import CaroSimpleState, Move, Side
from tictactoe.ai.rollout import RandomRollout


class CaroSearchResult(NamedTuple):
    move: Move
    value: float
    iterations: int = 1
    nodes: int = 1


class CaroMinimaxAgent:
    """Minimax with Alpha-Beta pruning for Caro."""
    
    def __init__(self, depth: int = 2):
        self.depth = depth
        self.nodes_evaluated = 0
    
    def choose_move(self, state: CaroSimpleState, rng: Random) -> CaroSearchResult:
        """Choose best move using Minimax."""
        self.nodes_evaluated = 0
        legal_moves = state.get_legal_moves()
        
        if not legal_moves:
            raise ValueError("No legal moves available")
        
        if len(legal_moves) == 1:
            return CaroSearchResult(legal_moves[0], 0.0)
        
        # Evaluate all moves
        best_move = legal_moves[0]
        best_value = float('-inf') if state.to_move == Side.RED else float('inf')
        
        for move in legal_moves:
            next_state = state.play(move)
            value = self._minimax(next_state, self.depth - 1, 
                                 float('-inf'), float('inf'),
                                 state.to_move == Side.RED)
            
            if state.to_move == Side.RED and value > best_value:
                best_value = value
                best_move = move
            elif state.to_move == Side.BLACK and value < best_value:
                best_value = value
                best_move = move
        
        return CaroSearchResult(best_move, best_value, nodes=self.nodes_evaluated)
    
    def _minimax(self, state: CaroSimpleState, depth: int, 
                 alpha: float, beta: float, is_max: bool) -> float:
        """Minimax with Alpha-Beta pruning."""
        self.nodes_evaluated += 1
        
        # Terminal or max depth
        if depth == 0 or state.is_terminal():
            return state.evaluate()
        
        if is_max:  # RED (maximizer)
            value = float('-inf')
            for move in state.get_legal_moves():
                child_value = self._minimax(state.play(move), depth - 1, alpha, beta, False)
                value = max(value, child_value)
                alpha = max(alpha, value)
                if beta <= alpha:
                    break  # Beta cutoff
            return value
        else:  # BLACK (minimizer)
            value = float('inf')
            for move in state.get_legal_moves():
                child_value = self._minimax(state.play(move), depth - 1, alpha, beta, True)
                value = min(value, child_value)
                beta = min(beta, value)
                if beta <= alpha:
                    break  # Alpha cutoff
            return value


class CaroMCTSAgent:
    """MCTS for Caro."""
    
    def __init__(self, iterations: int = 100, exploration: float = 1.4):
        self.iterations = iterations
        self.exploration = exploration
        self.rollout = RandomRollout()
    
    def choose_move(self, state: CaroSimpleState, rng: Random) -> CaroSearchResult:
        """Choose best move using MCTS."""
        legal_moves = state.get_legal_moves()
        
        if not legal_moves:
            raise ValueError("No legal moves available")
        
        if len(legal_moves) == 1:
            return CaroSearchResult(legal_moves[0], 0.0)
        
        # Build tree
        root = MCTSNode(state, None)
        
        for _ in range(self.iterations):
            node = root.select_child(self.exploration)
            value = self._playout(node.state, rng)
            node.backup(value)
        
        # Choose best move by visit count
        best_child = max(root.children, key=lambda c: c.visits)
        
        return CaroSearchResult(best_child.move, best_child.mean_value,
                               iterations=self.iterations,
                               nodes=len(root.children))
    
    def _playout(self, state: CaroSimpleState, rng: Random) -> float:
        """Random playout from state."""
        while not state.is_terminal():
            moves = state.get_legal_moves()
            if not moves:
                break
            move = rng.choice(moves)
            state = state.play(move)
        
        # Return evaluation
        result = state.get_winner()
        if result == Side.RED:
            return 1.0
        elif result == Side.BLACK:
            return 0.0
        else:
            return 0.5


class MCTSNode:
    """MCTS tree node."""
    
    def __init__(self, state: CaroSimpleState, move: Optional[Move]):
        self.state = state
        self.move = move
        self.visits = 0
        self.value = 0.0
        self.children: List['MCTSNode'] = []
        self.parent: Optional['MCTSNode'] = None
        self._expanded = False
    
    @property
    def mean_value(self) -> float:
        return self.value / self.visits if self.visits > 0 else 0.0
    
    def select_child(self, exploration: float) -> "MCTSNode":
        """Select child using UCB or expand if needed."""
        if not self._expanded:
            # Expand this node
            for move in self.state.get_legal_moves():
                child = MCTSNode(self.state.play(move), move)
                child.parent = self
                self.children.append(child)
            self._expanded = True
        
        if not self.children:
            return self
        
        # UCB selection (non-recursive to avoid stack overflow)
        import math
        node = self
        
        while node.children and node._expanded:
            best_child = None
            best_ucb = float('-inf')
            
            for child in node.children:
                if child.visits == 0:
                    ucb = float('inf')
                else:
                    mean = child.value / child.visits
                    exploitation = mean
                    exploration_term = exploration * math.sqrt(math.log(node.visits) / child.visits)
                    ucb = exploitation + exploration_term
                
                if ucb > best_ucb:
                    best_ucb = ucb
                    best_child = child
            
            if best_child is None:
                break
            
            if best_child.visits == 0:
                return best_child
            
            node = best_child
        
        return node
    
    def backup(self, value: float):
        """Backup value to ancestors."""
        node = self
        while node is not None:
            node.visits += 1
            node.value += value
            node = node.parent
