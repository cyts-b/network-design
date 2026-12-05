"""Registry of the algorithms compared in the paper.

Keys are the identifiers used in the research datasets (``algorithm`` column);
abbreviations are those of the paper.
"""

from dataclasses import dataclass
from functools import partial

from . import exact, heuristics, metaheuristics


@dataclass(frozen=True)
class Algorithm:
    key: str
    abbreviation: str
    name: str
    function: object
    stochastic: bool = False
    time_budgeted: bool = False


ALGORITHMS = {
    a.key: a
    for a in [
        Algorithm("local", "LS", "Local Search", heuristics.local_search),
        Algorithm("delta", "DC", "Delta Change", heuristics.delta_change, stochastic=True),
        Algorithm(
            "delta2",
            "NDC",
            "Nested Delta Change",
            partial(heuristics.delta_change_recursive, recursion_level=2),
            stochastic=True,
        ),
        Algorithm("edge", "ET", "Edge Turn", heuristics.edge_turn),
        Algorithm(
            "edge2",
            "NET",
            "Nested Edge Turn",
            partial(heuristics.edge_turn_recursive, recursion_level=2),
        ),
        Algorithm("tabu", "Tabu", "Tabu Search", metaheuristics.tabu, time_budgeted=True),
        Algorithm(
            "vns",
            "VNS",
            "Variable Neighbourhood Search",
            metaheuristics.vns,
            stochastic=True,
            time_budgeted=True,
        ),
        Algorithm(
            "shuffle_local",
            "VSLS",
            "High Valency Shuffle with Local Search",
            metaheuristics.high_valency_shuffle_local_search,
        ),
        Algorithm(
            "shuffle_del",
            "VSDC",
            "High Valency Shuffle with Delta Change",
            metaheuristics.high_valency_shuffle_delta_change,
            stochastic=True,
        ),
        Algorithm(
            "shuffle_edge",
            "VSET",
            "High Valency Shuffle with Edge Turn",
            metaheuristics.high_valency_shuffle_edge_turn,
        ),
        Algorithm(
            "opt",
            "OPT",
            "Exhaustive enumeration (Prüfer sequences)",
            exact.optimal_from_prufer_sequence,
        ),
    ]
}
for _ne in (3, 5, 7, 9, 12, 15):
    ALGORITHMS[f"edge_{_ne}"] = Algorithm(
        f"edge_{_ne}",
        f"RET-{_ne}",
        f"Reduced Edge Turn ({_ne} closest nodes)",
        partial(heuristics.edge_turn_closest, n_neighbours=_ne),
    )
    ALGORITHMS[f"meta_edge_{_ne}"] = Algorithm(
        f"meta_edge_{_ne}",
        f"VSRET-{_ne}",
        f"High Valency Shuffle with Reduced Edge Turn ({_ne} closest nodes)",
        partial(metaheuristics.high_valency_shuffle_edge_turn_closest, n_neighbours=_ne),
    )
del _ne


def get_algorithm(name):
    """Look up an algorithm by dataset key (``"shuffle_edge"``) or abbreviation (``"VSET"``)."""
    if name in ALGORITHMS:
        return ALGORITHMS[name]
    for algorithm in ALGORITHMS.values():
        if algorithm.abbreviation.lower() == name.lower():
            return algorithm
    known = ", ".join(sorted(a.abbreviation for a in ALGORITHMS.values()))
    raise KeyError(f"unknown algorithm {name!r}; known: {known}")
