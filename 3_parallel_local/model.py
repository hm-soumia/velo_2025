from dataclasses import dataclass
from typing import Dict
import numpy as np
import pandas as pd


@dataclass
class State:
    """Represents the state of bikes at two stations.

    Attributes:
        mailly: Number of bikes at Mailly station
        moulin: Number of bikes at Moulin station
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
        - Update the state by moving bikes between stations based on probabilities
        - If a station has no bikes available, increment the appropriate unmet demand counter
    """
    # TODO: Implement the step logic including unmet tracking
#    pass
    mailly = state.mailly
    moulin = state.moulin
    unmet_mailly = state.unmet_mailly
    unmet_moulin = state.unmet_moulin

    #Mailly -> Moulin
    if rng.random() < p1:
        if mailly > 0:
            mailly -= 1
            moulin += 1
        else:
            unmet_mailly += 1

    #Moulin -> Mailly
    if rng.random() < p2:
        if moulin > 0:
            moulin -= 1
            mailly += 1
        else:
            unmet_moulin += 1

    # Track integer metrics 
    metrics["mailly"] = mailly
    metrics["moulin"] = moulin
    metrics["unmet_mailly"] = unmet_mailly
    metrics["unmet_moulin"] = unmet_moulin

    return State(
        mailly=mailly,
        moulin=moulin,
        unmet_mailly=unmet_mailly,
        unmet_moulin=unmet_moulin,
    )


def run_simulation(
    initial_mailly: int,
    initial_moulin: int,
    steps: int,
    p1: float,
    p2: float,
    seed: int,
) -> Dict[str, list]:
    """Run a complete bike-sharing simulation with extended metrics.

    Args:
        initial: Initial state of the system
        steps: Number of simulation steps to run
        p1: Probability of movement from Mailly to Moulin
        p2: Probability of movement from Moulin to Mailly
        seed: Random seed for reproducibility

    Returns:
        - Dictionary indexed by step, metrics including:
            - 'mailly': Number of bikes at Mailly station
            - 'moulin': Number of bikes at Moulin station
            - 'unmet_mailly': Number of unmet requests at Mailly
            - 'unmet_moulin': Number of unmet requests at Moulin
            - 'final_imbalance': Final difference between station bike counts

    Note:
        - Create the state object with initial bike counts
        - Initialize metrics dictionary with all required counters
        - Record state at each time step for the DataFrame
        - Calculate final imbalance as mailly - moulin
    """
    # TODO: Implement the simulation loop with extended metrics
   # pass
    rng = np.random.default_rng(seed)

    state = State(mailly=initial_mailly, moulin=initial_moulin)

    metrics: Dict[str, list] = {
        "mailly": [],
        "moulin": [],
        "unmet_mailly": [],
        "unmet_moulin": [],
        "final_imbalance": [],
    }

    def record(s: State) -> None:
        metrics["mailly"].append(s.mailly)
        metrics["moulin"].append(s.moulin)
        metrics["unmet_mailly"].append(s.unmet_mailly)
        metrics["unmet_moulin"].append(s.unmet_moulin)
        metrics["final_imbalance"].append(s.mailly - s.moulin)

    # initial state 
    record(state)

    #record each subsequent step
    for _ in range(steps):
        step_metrics: Dict[str, int] = {
            "mailly": state.mailly,
            "moulin": state.moulin,
            "unmet_mailly": state.unmet_mailly,
            "unmet_moulin": state.unmet_moulin,
        }
        state = step(state, p1, p2, rng, step_metrics)
        record(state)

    return metrics
