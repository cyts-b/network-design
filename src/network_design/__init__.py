"""Heuristic methods for minimum-cost pipeline network design.

Companion package to Yeates, Schmidt-Hattenberger, Weinzierl & Bruhn (2021),
*Heuristic Methods for Minimum-Cost Pipeline Network Design – a Node Valency Transfer
Metaheuristic*, Networks and Spatial Economics 21(4), 839–871,
https://doi.org/10.1007/s11067-021-09550-9.

Quick start::

    import network_design as nd

    tree = nd.starting_tree(nd.load_network("random_7_sources", 3))
    solution, cost = nd.high_valency_shuffle_edge_turn(tree, nd.cost_capacity)
"""

from .algorithms import ALGORITHMS, Algorithm, get_algorithm
from .data import (
    list_datasets,
    load_emitters,
    load_network,
    load_solutions,
    load_stored_solution,
)
from .exact import optimal_from_prufer_sequence
from .heuristics import (
    delta_change,
    delta_change_recursive,
    edge_turn,
    edge_turn_closest,
    edge_turn_recursive,
    local_search,
)
from .metaheuristics import (
    high_valency_shuffle,
    high_valency_shuffle_delta_change,
    high_valency_shuffle_edge_turn,
    high_valency_shuffle_edge_turn_closest,
    high_valency_shuffle_local_search,
    high_valency_transfer,
    tabu,
    vns,
)
from .network import (
    COST_EXPONENT,
    build_network,
    calculate_flows,
    complete_graph,
    cost_capacity,
    distance,
    network_cost,
    run_timed,
    starting_tree,
)

__version__ = "1.0.0"

__all__ = [
    "ALGORITHMS",
    "Algorithm",
    "COST_EXPONENT",
    "build_network",
    "calculate_flows",
    "complete_graph",
    "cost_capacity",
    "delta_change",
    "delta_change_recursive",
    "distance",
    "edge_turn",
    "edge_turn_closest",
    "edge_turn_recursive",
    "get_algorithm",
    "high_valency_shuffle",
    "high_valency_shuffle_delta_change",
    "high_valency_shuffle_edge_turn",
    "high_valency_shuffle_edge_turn_closest",
    "high_valency_shuffle_local_search",
    "high_valency_transfer",
    "list_datasets",
    "load_emitters",
    "load_network",
    "load_solutions",
    "load_stored_solution",
    "local_search",
    "network_cost",
    "optimal_from_prufer_sequence",
    "run_timed",
    "starting_tree",
    "tabu",
    "vns",
]
