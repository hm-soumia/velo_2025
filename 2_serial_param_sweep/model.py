from dataclasses import dataclass
from typing import Dict
import numpy as np


@dataclass
class State:
    """Represents the state of bikes at two stations.

    Attributes:
        mailly: Number of bikes at Mailly station
        moulin: Number of bikes at Moulin station
        unmet_mailly: Number of unmet requests at Mailly
        unmet_moulin: Number of unmet requests at Moulin
    """

    mailly: int
    moulin: int
    unmet_mailly: int = 0
    unmet_moulin: int = 0


def step(
    state: State,
    p1: float,
    p2: float,
    rng: np.random.Generator,
    metrics: Dict[str, int],  
) -> State:
    """Simulate one time step of the bike-sharing system.

    Args:
        state: Current state of the system (bike counts at each station)
        p1: Probability of a user wanting to go from Mailly to Moulin
        p2: Probability of a user wanting to go from Moulin to Mailly
        rng: Random number generator for stochastic events
        metrics: Dictionary to track simulation metrics (unmet demand, etc.)

    Returns:
        Updated state after one simulation step

    Note:
        - If a station has no bikes available, increment the appropriate unmet demand counter
        - Update the state by moving bikes between stations based on probabilities
    """
    # TODO: Implement the step logic
    mailly, moulin = state.mailly, state.moulin
    unmet_mailly, unmet_moulin = state.unmet_mailly, state.unmet_moulin
    
    # Mailly -> Moulin
    if rng.random() < p1:
        if mailly > 0:
            mailly -= 1
            moulin += 1
        else:
            unmet_mailly += 1
    
    # Moulin -> Mailly
    if rng.random() < p2:
        if moulin > 0:
            moulin -= 1
            mailly += 1
        else:
            unmet_moulin += 1
    
    return State(mailly=mailly, moulin=moulin, 
                 unmet_mailly=unmet_mailly, unmet_moulin=unmet_moulin)


def run_simulation(
    initial_mailly: int,
    initial_moulin: int,
    steps: int,
    p1: float,
    p2: float,
    seed: int,
) -> Dict[str, list]:
    """Run a complete bike-sharing simulation.

    Args:
        initial_mailly: Initial number of bikes at Mailly station
        initial_moulin: Initial number of bikes at Moulin station
        steps: Number of simulation steps to run
        p1: Probability of movement from Mailly to Moulin
        p2: Probability of movement from Moulin to Mailly
        seed: Random seed for reproducibility

    Returns:
        - Dictionary indexed by step with metrics including:
            - 'mailly': Number of bikes at Mailly station
            - 'moulin': Number of bikes at Moulin station
            - 'unmet_mailly': Number of unmet requests at Mailly
            - 'unmet_moulin': Number of unmet requests at Moulin
            - 'final_imbalance': Final difference between station bike counts

    Note:
        - Create the state object with initial bike counts
        - Initialize metrics dictionary with appropriate counters
        - Record state at each time step for the DataFrame
        - Calculate final_imbalance for each step as mailly - moulin
    """
    # TODO: Implement the simulation loop
    rng = np.random.default_rng(seed)
    
    #initial state
    state = State(mailly=initial_mailly, moulin=initial_moulin)
    
    # Initialize metrics 
    metrics = {
        'mailly': [state.mailly],
        'moulin': [state.moulin],
        'unmet_mailly': [state.unmet_mailly],
        'unmet_moulin': [state.unmet_moulin],
        'imbalance': [state.mailly - state.moulin]
    }
    
    for t in range(1, steps + 1):
        current_metrics = {
            'mailly': state.mailly,
            'moulin': state.moulin,
            'unmet_mailly': state.unmet_mailly,
            'unmet_moulin': state.unmet_moulin
        }
        
        state = step(state, p1, p2, rng, current_metrics)
        
        metrics['mailly'].append(state.mailly)
        metrics['moulin'].append(state.moulin)
        metrics['unmet_mailly'].append(state.unmet_mailly)
        metrics['unmet_moulin'].append(state.unmet_moulin)
        metrics['imbalance'].append(state.mailly - state.moulin)
   
   
    metrics['final_imbalance'] = [state.mailly - state.moulin]
    
    return metrics 

