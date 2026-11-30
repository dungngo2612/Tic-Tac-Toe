#!/usr/bin/env python3
"""
Demo: Simple Caro game with Minimax vs MCTS.
"""
import sys
sys.path.insert(0, 'src')

from random import Random
from tictactoe.game.caro_simple import CaroSimpleState, Side
from tictactoe.ai.caro_agents import CaroMinimaxAgent, CaroMCTSAgent


def play_game(agent1_name: str, agent1, agent2_name: str, agent2, seed: int = 42):
    """Play one game between two agents."""
    state = CaroSimpleState()
    rng = Random(seed)
    agents = {
        Side.RED: (agent1_name, agent1),
        Side.BLACK: (agent2_name, agent2)
    }
    
    print(f"\n{'='*70}")
    print(f"GAME: {agent1_name} (RED) vs {agent2_name} (BLACK)")
    print(f"{'='*70}\n")
    
    print("Initial board:")
    print(state)
    print()
    
    move_count = 0
    while not state.is_terminal() and move_count < 50:
        agent_name, agent = agents[state.to_move]
        side_name = "RED" if state.to_move == Side.RED else "BLACK"
        
        result = agent.choose_move(state, rng)
        move_count += 1
        
        print(f"Move {move_count}: {agent_name:20s} ({side_name}) plays {result.move}")
        if hasattr(result, 'nodes'):
            print(f"         Nodes evaluated: {result.nodes}")
        
        state = state.play(result.move)
        print(state)
        print()
    
    winner = state.get_winner()
    print(f"{'='*70}")
    if winner == Side.RED:
        print(f"RESULT: RED (Minimax) WINS in {move_count} moves!")
    elif winner == Side.BLACK:
        print(f"RESULT: BLACK (MCTS) WINS in {move_count} moves!")
    else:
        print(f"RESULT: DRAW after {move_count} moves")
    print(f"{'='*70}\n")
    
    return winner


def benchmark_agents(num_games: int = 2, seed_start: int = 42):
    """Benchmark: Minimax vs MCTS multiple times."""
    print(f"\n{'='*70}")
    print(f"BENCHMARK: Minimax (depth=2) vs MCTS (100 iter)")
    print(f"Games: {num_games}, starting seed: {seed_start}")
    print(f"{'='*70}\n")
    
    minimax_wins = 0
    mcts_wins = 0
    draws = 0
    
    for game_num in range(num_games):
        print(f"\n--- Game {game_num + 1}/{num_games} ---")
        
        minimax = CaroMinimaxAgent(depth=2)
        mcts = CaroMCTSAgent(iterations=100, exploration=1.4)
        
        # Alternate who goes first
        if game_num % 2 == 0:
            winner = play_game("Minimax", minimax, "MCTS", mcts, seed=seed_start + game_num)
        else:
            winner = play_game("MCTS", mcts, "Minimax", minimax, seed=seed_start + game_num)
        
        if winner == Side.RED:
            minimax_wins += 1
        elif winner == Side.BLACK:
            mcts_wins += 1
        else:
            draws += 1
    
    print(f"\n{'='*70}")
    print("BENCHMARK RESULTS:")
    print(f"Minimax: {minimax_wins} wins")
    print(f"MCTS:    {mcts_wins} wins")
    print(f"Draws:   {draws}")
    print(f"{'='*70}\n")


if __name__ == "__main__":
    # Test 1: Single game
    print("\n" + "="*70)
    print("TEST 1: Minimax (depth=2) vs MCTS (100 iterations)")
    print("="*70)
    minimax = CaroMinimaxAgent(depth=2)
    mcts = CaroMCTSAgent(iterations=100, exploration=1.4)
    play_game("Minimax", minimax, "MCTS", mcts, seed=42)
    
    # Test 2: Multiple games
    benchmark_agents(num_games=2, seed_start=42)
    
    print("\n✓ Caro demo complete!")
