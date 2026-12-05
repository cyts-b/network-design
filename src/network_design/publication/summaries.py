"""Quantities of the paper's figures and tables, computed from the stored research results.

Nothing here re-runs an optimisation. Three kinds of values are distinguished in the outputs:

* **stored**: taken from the research datasets (costs, topologies and wall-clock times of the
  published runs);
* **recomputed**: derived anew here, e.g. power-law fits of the stored times, or the cost of the
  minimum spanning tree (which the datasets do not store);
* **published**: numbers as printed in the paper, listed only for side-by-side comparison.

"Percent optimal" is the share of instances whose solution has exactly the undirected edge set
of the reference: the stored exhaustive optimum where one exists, otherwise ("optimal*") the
cheapest stored solution among the compared algorithms, ties going to the first algorithm in
the comparison order.
"""

import math
from functools import cache

import numpy as np

from .. import data
from ..algorithms import ALGORITHMS
from ..instances import RANDOM_SETS
from ..network import cost_capacity, network_cost, starting_tree

#: Algorithms compared in Sects. 3.1 and 3.2 (comparison order of the paper's analyses).
COMPARED = [
    "local",
    "vns",
    "tabu",
    "delta",
    "delta2",
    "edge",
    "edge2",
    "shuffle_edge",
    "shuffle_del",
    "shuffle_local",
]
#: Algorithms compared for clusters 4 and 5 (the nested methods were omitted, Table 3).
COMPARED_LARGE_CLUSTERS = [
    "local",
    "vns",
    "tabu",
    "delta",
    "edge",
    "shuffle_edge",
    "shuffle_del",
    "shuffle_local",
]
#: Algorithms of the reduced Edge Turn study (Fig. 16).
REDUCED = [
    "meta_edge_full",
    "edge",
    *(f"edge_{k}" for k in (3, 5, 7, 9, 12, 15)),
    *(f"meta_edge_{k}" for k in (3, 5, 7, 9, 12, 15)),
]
#: Sources per random set used for the time-complexity fits (Fig. 14, Table 4).
FIT_SIZES = [5, 6, 7, 8, 9, 12, 18, 23, 28]
#: Number of sources of the large graph (cluster 6) at which times are predicted (Table 5).
LARGE_GRAPH_SOURCES = 94

#: Table 4 as printed in the paper (A in units of 1e-4 s).
PUBLISHED_TABLE4 = {
    "local": (0.90, 4.17), "delta": (0.34, 4.32), "edge": (0.68, 3.80), "tabu": (3.51, 4.52),
    "vns": (4.13, 4.48), "delta2": (0.38, 5.32), "edge2": (0.63, 5.69),
    "shuffle_local": (0.81, 5.21), "shuffle_del": (3.84, 4.59), "shuffle_edge": (2.97, 4.39),
}  # fmt: skip
#: Table 5 as printed in the paper: predicted h, measured h, cost difference % vs VSET.
PUBLISHED_TABLE5 = {
    "MST": (0.0, 0.0, 33.6), "local": (4.35, 2.09, 0.19), "edge": (0.61, 0.31, 2.6),
    "delta": (3.22, 0.93, 0.94), "tabu": (82.34, 25.89, 0.03), "vns": (79.92, 24.89, 0.19),
    "shuffle_edge": (30.66, 25.24, 0.0),
}  # fmt: skip


def label(key):
    """Abbreviation used in the paper for an algorithm key."""
    if key == "meta_edge_full":
        return "VSET"
    if key == "MST":
        return "MST"
    return ALGORITHMS[key].abbreviation


@cache
def _stored(dataset):
    sol = (
        data.load_solutions(dataset).select(["instance", "algorithm", "cost", "time_s"]).to_pydict()
    )
    cost = {
        (i, a): c for i, a, c in zip(sol["instance"], sol["algorithm"], sol["cost"], strict=True)
    }
    time = {
        (i, a): t for i, a, t in zip(sol["instance"], sol["algorithm"], sol["time_s"], strict=True)
    }
    return cost, time, data.stored_topologies(dataset)


def reference(dataset, algorithms, use_optimum=True):
    """Reference solution per instance: ``{instance: (algorithm, cost)}``.

    The stored exhaustive optimum (``opt``) if the dataset has one and ``use_optimum``;
    otherwise the cheapest of ``algorithms`` (first in order on ties).
    """
    cost, _, _ = _stored(dataset)
    out = {}
    for i in data.instance_ids(dataset):
        if use_optimum and (i, "opt") in cost:
            out[i] = ("opt", cost[(i, "opt")])
        else:
            costs = [cost[(i, a)] for a in algorithms]
            j = int(np.argmin(costs))
            out[i] = (algorithms[j], costs[j])
    return out


def percent_optimal(dataset, algorithms=COMPARED, use_optimum=True):
    """Percent optimal (or optimal*) and mean stored time for each algorithm of a dataset.

    Returns:
        ``{algorithm: {"percent_optimal": .., "mean_time_s": .., "reference": ..}}``
    """
    return _percent_optimal(dataset, tuple(algorithms), use_optimum)


@cache
def _percent_optimal(dataset, algorithms, use_optimum):
    cost, time, topo = _stored(dataset)
    ref = reference(dataset, list(algorithms), use_optimum)
    ids = data.instance_ids(dataset)
    out = {}
    for a in algorithms:
        not_opt = sum(topo[(i, a)] != topo[(i, ref[i][0])] for i in ids)
        out[a] = {
            "percent_optimal": 100 - not_opt / len(ids) * 100,
            "mean_time_s": float(np.mean([time[(i, a)] for i in ids])),
            "reference": "optimal" if ref[ids[0]][0] == "opt" else "optimal*",
        }
    return out


def random_set_summary(n_sources):
    """Fig. 9 (4-8 sources, exhaustive optimum) or Fig. 10 (9-28 sources, optimal*)."""
    dataset = f"random_{n_sources}_sources"
    return {
        "dataset": dataset,
        "n_sources": n_sources,
        "n_instances": RANDOM_SETS[n_sources],
        "algorithms": percent_optimal(dataset),
    }


def grid_algorithms(cluster):
    return COMPARED_LARGE_CLUSTERS if cluster in (4, 5) else COMPARED


def grid_summary(cluster):
    """Fig. 12: percent optimal (cluster 1) or optimal* (clusters 2-5) and mean stored time."""
    dataset = f"grid_cluster_{cluster}"
    return {
        "dataset": dataset,
        "cluster": cluster,
        "n_sink_locations": len(data.instance_ids(dataset)),
        "algorithms": percent_optimal(dataset, grid_algorithms(cluster)),
    }


def reduced_edge_turn_summary():
    """Fig. 16: RET-ne and VSRET-ne against full ET and VSET (optimal* over these 14 runs)."""
    return percent_optimal("reduced_edge_turn_28_sources", REDUCED, use_optimum=False)


def mean_times():
    """Mean stored time per algorithm and number of sources (Fig. 14)."""
    return {
        a: [percent_optimal(f"random_{n}_sources")[a]["mean_time_s"] for n in FIT_SIZES]
        for a in COMPARED
    }


@cache
def power_law_fits():
    """Table 4: weighted least-squares fit of ``log t = log A + B log n`` (weights ``sqrt(t)``).

    Returns ``{algorithm: {"A": .., "B": .., "predicted_h_94": ..}}`` (recomputed).
    """
    times = mean_times()
    fits = {}
    for a in COMPARED:
        y = np.array(times[a])
        b, log_a = np.polyfit(np.log(FIT_SIZES), np.log(y), deg=1, w=np.sqrt(y))
        coef = float(np.exp(log_a))
        fits[a] = {
            "A": coef,
            "B": float(b),
            "predicted_h_94": coef * LARGE_GRAPH_SOURCES ** float(b) / 3600,
        }
    return fits


def mst_cost_cluster6():
    """Cost of the Euclidean MST starting tree of the 95-node network (recomputed)."""
    tree = starting_tree(data.load_network("large_graph_cluster_6", 0))
    return float(network_cost(cost_capacity, tree))


def large_graph_summary():
    """Table 5: predicted times (recomputed fits), measured times and costs (stored)."""
    cost, time, _ = _stored("large_graph_cluster_6")
    fits = power_law_fits()
    best = cost[(0, "shuffle_edge")]
    rows = {}
    for a in ["local", "edge", "delta", "tabu", "vns", "shuffle_edge"]:
        rows[a] = {
            "predicted_h": fits[a]["predicted_h_94"],
            "measured_h": time[(0, a)] / 3600,
            "cost": cost[(0, a)],
            "cost_difference_percent": 100 * (cost[(0, a)] / best - 1),
        }
    mst = mst_cost_cluster6()
    rows["MST"] = {
        "predicted_h": 0.0,
        "measured_h": 0.0,
        "cost": mst,
        "cost_difference_percent": 100 * (mst / best - 1),
    }
    return rows


def emitter_clusters():
    """Table 2: emitters, distinct locations and nodes (with the sink) per cluster."""
    em = data.load_emitters().select(["spatial_cluster_euc", "geometry_x", "geometry_y", "em_mean"])
    em = em.to_pydict()
    out = {}
    for k in range(1, 7):
        rows = [i for i, c in enumerate(em["spatial_cluster_euc"]) if c == k]
        locations = {(em["geometry_x"][i], em["geometry_y"][i]) for i in rows}
        out[k] = {
            "emitters": len(rows),
            "locations": len(locations),
            "nodes": len(locations) + 1,
            "emissions_t_per_yr": math.fsum(em["em_mean"][i] for i in rows),
        }
    return out


def grid_search_overview():
    """Table 3: omitted algorithms, number of sink locations, guaranteed optimum available."""
    out = {}
    for k in range(1, 6):
        dataset = f"grid_cluster_{k}"
        algorithms = set(data.metadata(dataset)["algorithms_in_column_order"])
        omitted = [a for a in COMPARED if a not in algorithms]
        out[k] = {
            "omitted": [label(a) for a in omitted],
            "sink_locations": len(data.instance_ids(dataset)),
            "guaranteed_optimum": "opt" in algorithms,
        }
    return out


def sink_location_cost_range():
    """Increase of the reference cost between the cheapest and the dearest sink location.

    ``100 * (max / min - 1)`` over the sink locations of each cluster, with the reference
    cost of Fig. 12 (exhaustive optimum for cluster 1, optimal* otherwise).
    """
    out = {}
    for k in range(1, 6):
        ref = reference(f"grid_cluster_{k}", grid_algorithms(k))
        costs = [c for _, c in ref.values()]
        out[k] = 100 * (max(costs) / min(costs) - 1)
    return out


def high_valency_nodes(edges):
    degree = {}
    for e in edges:
        for n in e:
            degree[n] = degree.get(n, 0) + 1
    return {n for n, d in degree.items() if d > 2}


#: Fig. 13: the two cluster-2 examples (instance, compared algorithm, improved algorithm).
FIG13_PANELS = {"a": (10, "local", "shuffle_local"), "b": (1190, "shuffle_local", "delta2")}


def transformation_examples():
    """Fig. 13: cost saving and distances d1 (Eq. 6) and d2 (Eq. 7) of the two examples."""
    cost, _, topo = _stored("grid_cluster_2")
    out = {}
    for panel, (i, before, after) in FIG13_PANELS.items():
        e1, e2 = topo[(i, before)], topo[(i, after)]
        out[panel] = {
            "instance": i,
            "before": before,
            "after": after,
            "saving_percent": 100 * (cost[(i, after)] / cost[(i, before)] - 1),
            "d1": len(e1 ^ e2) // 2,
            "d2": len(high_valency_nodes(e1) ^ high_valency_nodes(e2)),
        }
    return out
