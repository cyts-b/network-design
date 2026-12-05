"""Cost model, flows, complete graph and the minimum-spanning-tree starting solution."""

import math
import random

import networkx as nx
import numpy as np
import pytest
from checks import assert_valid_solution, edge_set, is_spanning_tree, nodes_of

import network_design as nd


def line_network():
    """Sink at the origin, two sources on the x axis: 0 -- 1 -- 2."""
    return nd.build_network([(1, (1.0, 0.0), 2.0), (2, (2.0, 0.0), 4.0), (0, (0.0, 0.0), -6.0)])


def test_cost_exponent():
    assert nd.COST_EXPONENT == 0.6
    assert nd.cost_capacity(32.0) == 32.0**0.6
    assert math.isclose(nd.cost_capacity(32.0), 8.0, rel_tol=1e-15)


def test_distance_is_euclidean_and_symmetric():
    assert nd.distance((0.0, 0.0), (3.0, 4.0)) == 5.0
    a, b = (0.3, -1.7), (12.5, 4.25)
    assert nd.distance(a, b) == nd.distance(b, a)
    assert isinstance(nd.distance(a, b), np.float64)


def test_two_node_network_cost():
    graph = nd.build_network([(1, (0.0, 0.0), 8.0), (0, (3.0, 4.0), -8.0)])
    tree = nd.starting_tree(graph)
    assert tree[1][0]["edge_cap"] == 8.0
    assert math.isclose(nd.network_cost(nd.cost_capacity, tree), 5 * 8.0**0.6, rel_tol=1e-15)


def test_line_network_flows_and_cost():
    tree = nd.starting_tree(line_network())
    assert edge_set(tree) == {frozenset((0, 1)), frozenset((1, 2))}
    assert tree[1][2]["edge_cap"] == 4.0
    assert tree[0][1]["edge_cap"] == 6.0
    expected = 1.0 * 6.0**0.6 + 1.0 * 4.0**0.6
    assert math.isclose(nd.network_cost(nd.cost_capacity, tree), expected, rel_tol=1e-15)


def test_star_flows_equal_source_supplies():
    nodes = [(i, (math.cos(i), math.sin(i)), float(i)) for i in range(1, 6)]
    nodes.append((0, (0.0, 0.0), -15.0))
    graph = nd.build_network(nodes)
    graph.add_edges_from((0, i) for i in range(1, 6))
    flows = nd.calculate_flows(graph)
    assert [flows[0][i]["edge_cap"] for i in range(1, 6)] == [1.0, 2.0, 3.0, 4.0, 5.0]


def test_calculate_flows_copies_and_ignores_isolated_nodes():
    graph = line_network()
    graph.add_node(9, pos=(5.0, 5.0), cap=0.0)
    graph.add_edges_from([(0, 1), (1, 2)])
    result = nd.calculate_flows(graph)
    assert "edge_cap" not in graph[0][1]  # input not modified
    assert result[0][1]["edge_cap"] == 6.0 and result[1][2]["edge_cap"] == 4.0
    assert list(result.nodes) == list(graph.nodes)


def test_cost_uses_positions_not_weights():
    tree = nd.starting_tree(line_network())
    for u, v in tree.edges:
        tree[u][v]["weight"] = 1e9
    expected = 6.0**0.6 + 4.0**0.6
    assert math.isclose(nd.network_cost(nd.cost_capacity, tree), expected, rel_tol=1e-15)


def test_complete_graph():
    graph = line_network()
    graph.add_edge(1, 2)
    full = nd.complete_graph(graph)
    n = graph.number_of_nodes()
    assert full.number_of_edges() == n * (n - 1) // 2
    assert list(full.nodes) == list(graph.nodes)
    for node in full:
        assert list(full[node]) == [m for m in graph.nodes if m != node]
    for u, v, w in full.edges(data="weight"):
        assert w == nd.distance(full.nodes[u]["pos"], full.nodes[v]["pos"])
    assert graph.number_of_edges() == 1  # input not modified


def prim_mst(graph):
    """Independent Prim minimum spanning tree (numpy), as a set of label pairs."""
    labels = list(graph.nodes)
    xy = np.array([graph.nodes[n]["pos"] for n in labels])
    dist = np.hypot(xy[:, None, 0] - xy[None, :, 0], xy[:, None, 1] - xy[None, :, 1])
    in_tree = np.zeros(len(labels), bool)
    in_tree[0] = True
    best, parent = dist[0].copy(), np.zeros(len(labels), int)
    edges = set()
    for _ in range(len(labels) - 1):
        j = int(np.argmin(np.where(in_tree, np.inf, best)))
        edges.add(frozenset((labels[parent[j]], labels[j])))
        in_tree[j] = True
        closer = ~in_tree & (dist[j] < best)
        best[closer], parent[closer] = dist[j][closer], j
    return frozenset(edges)


@pytest.mark.parametrize("seed", range(5))
def test_starting_tree_is_euclidean_mst(seed):
    rng = random.Random(seed)
    nodes = [(i, (rng.random(), rng.random()), rng.random() * 100) for i in range(1, 12)]
    nodes.append((0, (rng.random(), rng.random()), -sum(c for *_, c in nodes)))
    graph = nd.build_network(nodes)
    tree = nd.starting_tree(graph)
    assert edge_set(tree) == prim_mst(graph)
    assert_valid_solution(tree, nd.network_cost(nd.cost_capacity, tree), nodes_of(graph))
    assert graph.number_of_edges() == 0


def test_mixed_label_types(mixed_tree):
    labels = list(mixed_tree.nodes)
    assert {type(n) for n in labels} == {str, int}
    assert is_spanning_tree(labels, list(mixed_tree.edges))
    assert_valid_solution(
        mixed_tree, nd.network_cost(nd.cost_capacity, mixed_tree), nodes_of(mixed_tree)
    )


def test_run_timed():
    tree = nd.starting_tree(line_network())
    solution, cost, seconds = nd.run_timed(tree, nd.cost_capacity, nd.local_search)
    assert cost == nd.network_cost(nd.cost_capacity, solution)
    assert seconds >= 0


def test_single_edge_network_algorithms():
    """With two nodes the only tree is returned unchanged by every deterministic method."""
    tree = nd.starting_tree(nd.build_network([(1, (0.0, 0.0), 3.0), (0, (1.0, 1.0), -3.0)]))
    for fn in (
        nd.local_search,
        nd.edge_turn,
        nd.edge_turn_recursive,
        nd.high_valency_shuffle_edge_turn,
    ):
        solution, cost = fn(tree, nd.cost_capacity)
        assert edge_set(solution) == edge_set(tree)
        assert cost == nd.network_cost(nd.cost_capacity, tree)


def test_flows_on_a_graph_from_networkx_generators():
    """Leaf peeling on a larger random tree equals subtree sums."""
    tree = nx.random_labeled_tree(30, seed=3)
    rng = random.Random(3)
    for n in tree:
        tree.nodes[n]["pos"] = (rng.random(), rng.random())
        tree.nodes[n]["cap"] = rng.random()
    tree.nodes[0]["cap"] = -sum(tree.nodes[n]["cap"] for n in tree if n != 0)
    flows = nd.calculate_flows(tree)
    assert_valid_solution(flows, nd.network_cost(nd.cost_capacity, flows), nodes_of(tree))
