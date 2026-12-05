"""Regression against seven fixture cases taken from the published experiments.

Each case holds an instance from the research datasets, its starting tree, and for every
algorithm the expected solution: the stored solution of the published runs, whose topology,
flows and cost were reproduced by re-running the implementation used for the publication.

Compared: undirected topology exactly; cost to a relative tolerance of 1e-12 (against the
recomputed and the stored values); flows within the rounding bound ``n * 2**-53 * sum|C|``.
Edge iteration order and bitwise costs are platform-dependent and are not required.
"""

import json
import math
from pathlib import Path

import pytest
from checks import COST_RTOL, assert_valid_solution, edge_set, flow_bound, nodes_of

import network_design as nd
from network_design.data import load_network

FIXTURES = Path(__file__).parent / "fixtures" / "fast"
CASES = {p.stem: json.loads(p.read_text()) for p in sorted((FIXTURES / "cases").glob("*.json"))}
RUNS = [(cid, alg) for cid, case in CASES.items() for alg in case["expected"]]
OPT_RUNS = [(cid, alg) for cid, alg in RUNS if "optimum" in CASES[cid]]


def case_nodes(case):
    """Fixture nodes as ``[(label, x, y, supply)]`` with original label types."""
    return [
        (int(n["label"]) if n["label_type"] == "int" else n["label"], n["x"], n["y"], n["cap"])
        for n in case["nodes"]
    ]


def topology(case, edges):
    labels = [n for n, *_ in case_nodes(case)]
    return sorted(sorted([labels.index(u), labels.index(v)]) for u, v in edges)


@pytest.fixture(scope="module")
def starting_trees():
    return {
        cid: nd.starting_tree(load_network(c["dataset"], c["instance"])) for cid, c in CASES.items()
    }


def test_seven_cases_present():
    index = json.loads((FIXTURES / "index.json").read_text())
    assert [c["id"] for c in index["cases"]] == list(CASES)
    assert len(CASES) == 7


@pytest.mark.parametrize("case_id", CASES)
def test_instance_nodes_match_fixture(case_id):
    case = CASES[case_id]
    graph = load_network(case["dataset"], case["instance"])
    assert nodes_of(graph) == case_nodes(case)
    types = [type(d["cap"]).__name__ for _, d in graph.nodes(data=True)]
    assert types == [
        {"float": "float", "numpy.float64": "float64"}[n["cap_type"]] for n in case["nodes"]
    ]
    sinks = [i for i, (*_, c) in enumerate(case_nodes(case)) if c < 0]
    assert sinks == [case["sink_order"]]


@pytest.mark.parametrize("case_id", CASES)
def test_starting_tree(case_id, starting_trees):
    case, tree = CASES[case_id], starting_trees[case_id]
    expected = case["initial_tree"]
    assert topology(case, tree.edges()) == sorted(sorted(e) for e in expected["edges"])
    cost = nd.network_cost(nd.cost_capacity, tree)
    assert math.isclose(cost, expected["cost_recomputed"], rel_tol=COST_RTOL, abs_tol=0)
    labels = [n for n, *_ in case_nodes(case)]
    supplies = {n: c for n, _, _, c in case_nodes(case)}
    bound = flow_bound(supplies)
    stored_flows = {
        frozenset((labels[u], labels[v])): q
        for (u, v), q in zip(expected["edges"], expected["edge_cap"], strict=True)
    }
    for u, v in tree.edges():
        assert abs(tree[u][v]["edge_cap"] - stored_flows[frozenset((u, v))]) <= bound
    # the starting tree is the Euclidean MST: weights are the Euclidean lengths
    for u, v, w in tree.edges(data="weight"):
        assert w == nd.distance(tree.nodes[u]["pos"], tree.nodes[v]["pos"])
    assert_valid_solution(tree, cost, case_nodes(case))


@pytest.mark.parametrize(("case_id", "algorithm"), RUNS)
def test_algorithm_reproduces_published_solution(case_id, algorithm, starting_trees):
    case = CASES[case_id]
    expected = case["expected"][algorithm]
    tree = starting_trees[case_id]
    before = nodes_of(tree), edge_set(tree)

    solution, cost = nd.get_algorithm(algorithm).function(tree, nd.cost_capacity)

    # input unchanged
    assert (nodes_of(tree), edge_set(tree)) == before
    # topology exactly as stored
    assert topology(case, solution.edges()) == expected["edges"]
    # cost: recomputed and stored values
    assert math.isclose(cost, expected["cost_recomputed"], rel_tol=COST_RTOL, abs_tol=0)
    assert math.isclose(cost, expected["cost_stored"], rel_tol=COST_RTOL, abs_tol=0)
    # flows as stored, within the rounding bound
    labels = [n for n, *_ in case_nodes(case)]
    supplies = {n: c for n, _, _, c in case_nodes(case)}
    bound = flow_bound(supplies)
    stored = {
        frozenset((labels[u], labels[v])): q
        for (u, v), q in zip(expected["edges_ordered"], expected["edge_cap"], strict=True)
    }
    for u, v in solution.edges():
        assert abs(solution[u][v]["edge_cap"] - stored[frozenset((u, v))]) <= bound
    # valid tree, conservation, objective recomputed independently
    assert_valid_solution(solution, cost, case_nodes(case))
    # the returned cost is the network cost of the returned tree
    assert cost == nd.network_cost(nd.cost_capacity, solution)


@pytest.mark.parametrize(("case_id", "algorithm"), OPT_RUNS)
def test_optimality_status(case_id, algorithm):
    """Equality with the stored exhaustive optimum (topology), for datasets that have one."""
    case = CASES[case_id]
    expected = case["expected"][algorithm]
    optimum = case["optimum"]
    is_optimal = expected["edges"] == optimum["edges"]
    assert is_optimal == expected["topology_optimal"]
    # no heuristic is cheaper than the guaranteed optimum
    assert expected["cost_recomputed"] >= optimum["cost_stored"] * (1 - COST_RTOL)
    if is_optimal:
        assert math.isclose(expected["cost_recomputed"], optimum["cost_stored"], rel_tol=COST_RTOL)


def test_agreement_with_best_known_solution():
    """Grid cluster 2 has no exhaustive optimum. The reproduced VSET solution of fast_04 is
    compared with the best known solution, the cheapest stored solution among the compared
    algorithms (optimal*): agreement with it is not a claim of optimality."""
    from network_design.publication.summaries import COMPARED, _stored, reference

    case = CASES["fast_04_grid2_hvs_transfer_step"]
    assert "optimum" not in case
    dataset, instance = case["dataset"], case["instance"]
    best_algorithm, best_cost = reference(dataset, COMPARED, use_optimum=False)[instance]
    _, _, topologies = _stored(dataset)
    expected = case["expected"]["shuffle_edge"]
    reproduced = {frozenset(e) for e in expected["edges"]}
    assert expected["cost_recomputed"] >= best_cost * (1 - COST_RTOL)
    same_value = math.isclose(expected["cost_recomputed"], best_cost, rel_tol=COST_RTOL)
    same_topology = reproduced == topologies[(instance, best_algorithm)]
    assert same_topology == same_value
    assert same_value  # on this instance VSET attains the best known solution


def test_cost_rounding_case_records_last_bit_difference():
    """fast_06: the stored and recomputed costs differ in the last bits only."""
    case = CASES["fast_06_random7_cost_rounding"]["expected"]["edge"]
    assert case["cost_stored"] != case["cost_recomputed"]
    assert math.isclose(case["cost_stored"], case["cost_recomputed"], rel_tol=1e-15)
