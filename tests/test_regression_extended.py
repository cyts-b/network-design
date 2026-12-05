"""Extended regression against the published experiments (opt-in: ``pytest -m extended``).

Scope (9,430 runs, a few CPU-minutes):

* LS, ET, NET, VSLS and VSET on every instance of ``random_7_sources``, ``random_8_sources``
  and ``grid_cluster_1``;
* exhaustive enumeration on the 50 instances of ``random_6_sources`` with ``id % 20 == 0``;
* VSET on 50 instances of ``grid_cluster_2`` (``id % 24 == 0``).

Every run starts from the Euclidean MST of the stored instance. Expected: the stored topology
(exactly), cost within 1e-12 relative of the recomputed and the stored value, a valid tree with
consistent flows and an independently recomputed objective. Bitwise cost and edge-order
agreement with the reference run are counted but not required. Runs are spread over all CPUs;
set ``NETWORK_DESIGN_EXTENDED_REPORT=<path>`` to write a JSON summary.
"""

import hashlib
import json
import math
import multiprocessing
import os
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pyarrow.parquet as pq
import pytest

pytestmark = pytest.mark.extended

FIXTURES = Path(__file__).parent / "fixtures" / "extended"


def fp_set(edges):
    canon = sorted(sorted([int(u), int(v)]) for u, v in edges)
    return hashlib.sha256(json.dumps(canon).encode()).hexdigest()


def tname(x):
    t = type(x)
    return t.__name__ if t.__module__ == "builtins" else f"{t.__module__}.{t.__qualname__}"


def fhex(x):
    return None if x is None else float(x).hex()


def fp_ordered(graph, idx):
    edges = []
    for u, v, d in graph.edges(data=True):
        c, w = d.get("edge_cap"), d.get("weight")
        edges.append([idx[u], idx[v], fhex(c), None if c is None else tname(c), fhex(w)])
    adj = [[idx[m] for m in graph.adj[n]] for n in graph.nodes]
    return hashlib.sha256(json.dumps([edges, adj]).encode()).hexdigest()


def run_instance(task):
    """Worker: all requested algorithms on one instance."""
    sys.path.insert(0, str(Path(__file__).parent))
    from checks import assert_valid_solution, nodes_of

    import network_design as nd
    from network_design.data import load_network

    dataset, instance, algorithms = task
    graph = load_network(dataset, instance)
    idx = {n: i for i, n in enumerate(graph.nodes)}
    tree = nd.starting_tree(graph)
    out = {
        "tree_fp_set": fp_set((idx[u], idx[v]) for u, v in tree.edges),
        "tree_fp_ordered": fp_ordered(tree, idx),
        "runs": {},
    }
    for algorithm in algorithms:
        start = time.perf_counter()
        solution, cost = nd.get_algorithm(algorithm).function(tree, nd.cost_capacity)
        seconds = time.perf_counter() - start
        valid, error = True, None
        try:
            assert_valid_solution(solution, cost, nodes_of(graph))
        except AssertionError as exc:  # reported by the test
            valid, error = False, str(exc)
        out["runs"][algorithm] = {
            "fp_set": fp_set((idx[u], idx[v]) for u, v in solution.edges),
            "fp_ordered": fp_ordered(solution, idx),
            "cost": float(cost),
            "cost_hex": float(cost).hex(),
            "valid": valid,
            "error": error,
            "seconds": seconds,
        }
    return dataset, instance, out


@pytest.fixture(scope="module")
def expected():
    rows = pq.read_table(FIXTURES / "expected_regression.parquet").to_pylist()
    grid2 = pq.read_table(FIXTURES / "expected_vset_grid2_verified.parquet").to_pylist()
    for r in grid2:
        r["expected_topology_fp"] = None  # topology compared with the stored solution
    return [r for r in rows + grid2 if r["include"]]


@pytest.fixture(scope="module")
def results(expected):
    tasks = defaultdict(list)
    for r in expected:
        tasks[(r["dataset"], r["instance"])].append(r["algorithm"])
    # heavy instances first
    order = sorted(tasks.items(), key=lambda kv: (kv[0][0] == "grid_cluster_1", -len(kv[1])))
    context = multiprocessing.get_context("spawn")
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=os.cpu_count(), mp_context=context) as pool:
        done = list(pool.map(run_instance, [(d, i, a) for (d, i), a in order], chunksize=4))
    wall = time.perf_counter() - start
    return {(d, i): out for d, i, out in done}, wall


def stored_topology_fp(dataset, instance, algorithm):
    from network_design import data

    edges = [e for e in data.stored_topologies(dataset)[(instance, algorithm)]]
    return fp_set(tuple(e) for e in edges)


def group_keys():
    rows = pq.read_table(
        FIXTURES / "expected_regression.parquet", columns=["dataset", "algorithm"]
    ).to_pylist()
    keys = sorted({(r["dataset"], r["algorithm"]) for r in rows})
    return [*keys, ("grid_cluster_2", "shuffle_edge")]


@pytest.mark.parametrize(("dataset", "algorithm"), group_keys())
def test_group(dataset, algorithm, expected, results):
    res, _ = results
    rows = [r for r in expected if r["dataset"] == dataset and r["algorithm"] == algorithm]
    assert rows
    failures = []
    for r in rows:
        inst = res[(r["dataset"], r["instance"])]
        run = inst["runs"][algorithm]
        expected_fp = r["expected_topology_fp"] or stored_topology_fp(
            dataset, r["instance"], algorithm
        )
        problems = []
        if inst["tree_fp_set"] != r.get("initial_tree_fp_set", inst["tree_fp_set"]):
            problems.append("starting tree")
        if run["fp_set"] != expected_fp:
            problems.append("topology")
        if not math.isclose(run["cost"], r["cost_recomputed"], rel_tol=1e-12, abs_tol=0):
            problems.append("cost vs recomputed")
        if not math.isclose(run["cost"], r["cost_stored"], rel_tol=1e-12, abs_tol=0):
            problems.append("cost vs stored")
        if not run["valid"]:
            problems.append(f"invalid: {run['error']}")
        if problems:
            failures.append((r["instance"], problems))
    assert not failures, failures[:10]


def test_summary(expected, results):
    res, wall = results
    summary = defaultdict(lambda: defaultdict(int))
    for r in expected:
        inst = res[(r["dataset"], r["instance"])]
        run = inst["runs"][r["algorithm"]]
        s = summary[f"{r['dataset']}|{r['algorithm']}"]
        s["n"] += 1
        s["cost_bitwise_recomputed"] += run["cost_hex"] == float(r["cost_recomputed"]).hex()
        s["cost_bitwise_stored"] += run["cost_hex"] == float(r["cost_stored"]).hex()
        s["starting_tree_order_equal"] += inst["tree_fp_ordered"] == r["initial_tree_fp_ordered"]
        s["seconds"] += run["seconds"]
    total = sum(s["n"] for s in summary.values())
    assert total == len(expected) == 9430
    path = os.environ.get("NETWORK_DESIGN_EXTENDED_REPORT")
    if path:
        Path(path).write_text(
            json.dumps({"runs": total, "wall_s": wall, "groups": summary}, indent=1, default=dict)
            + "\n"
        )
