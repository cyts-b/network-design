"""High-valency transfer step: an isolated high-valency node is reattached to its nearest node.

Two fixture cases record one transfer observed during VSET runs on published instances in
which the transferred node becomes isolated and the target is not its nearest node. For these
transfers, reattachment to the nearest node and reattachment to the transfer target (the
formulation of Table 1 of the paper) build different intermediate graphs. The expected values
follow nearest-node reattachment, which is the reattachment used for the published results.
"""

import json
import math
from pathlib import Path

import networkx as nx
import pytest
from checks import COST_RTOL, assert_valid_solution

import network_design as nd
from network_design.data import load_network
from network_design.metaheuristics import HVS_TARGETS, high_valency_transfer, nearest_nodes

CASES = {
    p.stem: json.loads(p.read_text())
    for p in sorted((Path(__file__).parent / "fixtures" / "fast" / "cases").glob("*hvs*.json"))
}


def rebuild(case, tree):
    """Graph of a recorded tree with the recorded edge order, adjacency order and flows."""
    base = load_network(case["dataset"], case["instance"])
    labels = list(base.nodes)
    graph = base.copy()
    for (u, v), q in zip(tree["edges_ordered"], tree["edge_cap"], strict=True):
        graph.add_edge(labels[u], labels[v], edge_cap=q)
    for node, order in zip(labels, tree["adjacency"], strict=True):
        graph._adj[node] = {labels[m]: graph._adj[node][labels[m]] for m in order}
    assert [[labels.index(u), labels.index(v)] for u, v in graph.edges] == tree["edges_ordered"]
    return graph, labels


def edges_idx(labels, edges):
    return sorted(sorted([labels.index(u), labels.index(v)]) for u, v in edges)


@pytest.fixture(params=sorted(CASES), scope="module")
def step(request):
    case = CASES[request.param]
    graph, labels = rebuild(case, case["hvs_step"]["incumbent_tree"])
    return case, case["hvs_step"], graph, labels


def test_step_is_a_distinguishing_transfer(step):
    _, hvs, graph, labels = step
    node = labels[hvs["high_valency_node"]]
    assert graph.degree(node) == hvs["degree"] > 2
    nearest = [labels.index(n) for n in nearest_nodes(nd.complete_graph(graph), node, HVS_TARGETS)]
    assert nearest == hvs["nearest_four"]
    assert hvs["target"] in nearest and hvs["target"] != nearest[0]
    # the target is not a neighbour, so the node is left isolated by the transfer
    assert labels[hvs["target"]] not in graph[node]


def test_isolated_node_is_reattached_to_nearest_node(step):
    _, hvs, graph, labels = step
    node, target = labels[hvs["high_valency_node"]], labels[hvs["target"]]
    nearest = labels[hvs["nearest_four"][0]]

    intermediate = high_valency_transfer(graph, node, target, nearest)

    assert list(intermediate[node]) == [nearest]
    assert hvs["expected"]["reattached_to"] == hvs["nearest_four"][0]
    assert edges_idx(labels, intermediate.edges) == hvs["expected"]["intermediate"]["edges"]
    # reattachment to the transfer target would give a different intermediate graph
    alternative = high_valency_transfer(graph, node, target, target)
    assert (
        edges_idx(labels, alternative.edges) == hvs["target_reattachment"]["intermediate"]["edges"]
    )
    assert edges_idx(labels, intermediate.edges) != edges_idx(labels, alternative.edges)
    # transferred edges: every former neighbour except the target is now joined to the target
    for former in hvs["former_neighbours"]:
        if former != hvs["target"]:
            assert intermediate.has_edge(target, labels[former])
    # the input graph is not modified
    assert graph.degree(node) == hvs["degree"]


def test_best_candidate_of_the_step(step):
    """Repair (break the cycle at each edge) and Edge Turn, as within VSET."""
    case, hvs, graph, labels = step
    node, target = labels[hvs["high_valency_node"]], labels[hvs["target"]]
    intermediate = high_valency_transfer(graph, node, target, labels[hvs["nearest_four"][0]])

    results = []
    try:
        for edge in nx.find_cycle(intermediate):
            candidate = intermediate.copy()
            candidate.remove_edge(*edge)
            improved, cost = nd.edge_turn(nd.calculate_flows(candidate), nd.cost_capacity)
            results.append([cost, improved])
    except nx.NetworkXNoCycle:
        improved, cost = nd.edge_turn(nd.calculate_flows(intermediate), nd.cost_capacity)
        results.append([cost, improved])
    results.sort(key=lambda x: x[0])
    cost, best = results[0]

    expected = hvs["expected"]["best_candidate"]
    assert edges_idx(labels, best.edges) == expected["edges"]
    assert math.isclose(cost, expected["cost"], rel_tol=COST_RTOL, abs_tol=0)
    nodes = [
        (n, d["pos"][0], d["pos"][1], d["cap"])
        for n, d in load_network(case["dataset"], case["instance"]).nodes(data=True)
    ]
    assert_valid_solution(best, cost, nodes)


def test_full_vset_run_reaches_stored_solution(step):
    case, *_ = step
    tree = nd.starting_tree(load_network(case["dataset"], case["instance"]))
    solution, cost = nd.high_valency_shuffle_edge_turn(tree, nd.cost_capacity)
    labels = list(tree.nodes)
    assert edges_idx(labels, solution.edges) == case["expected"]["shuffle_edge"]["edges"]
    assert math.isclose(cost, case["expected"]["shuffle_edge"]["cost_stored"], rel_tol=COST_RTOL)
