"""Deterministic heuristics, HVS and exhaustive enumeration on small synthetic instances.

Checks: valid candidate networks; local optimality with respect to each method's own
neighbourhood; ordering relations implied by the methods' definitions; exact optima found by
an independent brute force.
"""

import itertools
import math

import networkx as nx
import pytest
from checks import (
    COST_RTOL,
    assert_valid_solution,
    edge_set,
    independent_cost,
    is_spanning_tree,
    nodes_of,
    subtree_flows,
)
from conftest import small_instances

import network_design as nd
from network_design.heuristics import _edge_turn_candidates
from network_design.metaheuristics import high_valency_transfer, nearest_nodes

DETERMINISTIC = {
    "LS": nd.local_search,
    "ET": nd.edge_turn,
    "NET": nd.edge_turn_recursive,
    "VSLS": nd.high_valency_shuffle_local_search,
    "VSET": nd.high_valency_shuffle_edge_turn,
    "RET-3": lambda g, f: nd.edge_turn_closest(g, f, 3),
    "VSRET-3": lambda g, f: nd.high_valency_shuffle_edge_turn_closest(g, f, 3),
}


def tree_cost(nodes, edges):
    supplies = {n: c for n, _, _, c in nodes}
    positions = {n: (x, y) for n, x, y, _ in nodes}
    return independent_cost(positions, subtree_flows(supplies, edges))


def cycle_move_neighbours(tree):
    """All trees one cycle move away: add a non-edge, remove another edge of the cycle."""
    for u, v in itertools.combinations(tree.nodes, 2):
        if tree.has_edge(u, v):
            continue
        path = nx.shortest_path(tree, u, v)
        for a, b in zip(path, path[1:], strict=False):
            yield [e for e in tree.edges if set(e) != {a, b}] + [(u, v)]


def edge_turn_neighbours(tree):
    """All trees one edge-turn move away (remove an edge, reconnect through one of its ends)."""
    for a, b in tree.edges:
        rest = [e for e in tree.edges if set(e) != {a, b}]
        cut = tree.copy()
        cut.remove_edge(a, b)
        side_a = nx.node_connected_component(cut, a)
        for end, other_side in ((a, set(tree) - side_a), (b, side_a)):
            for m in other_side:
                yield rest + [(end, m)]


def assert_local_optimum(solution, cost, neighbours):
    nodes = nodes_of(solution)
    for edges in neighbours(solution):
        assert tree_cost(nodes, edges) >= cost * (1 - COST_RTOL)


@pytest.mark.parametrize("name", DETERMINISTIC)
def test_valid_solutions_and_unmodified_input(name, small_trees, mixed_tree):
    for tree in [*small_trees, mixed_tree]:
        before = (
            nodes_of(tree),
            edge_set(tree),
            [d["edge_cap"] for *_, d in tree.edges(data=True)],
        )
        solution, cost = DETERMINISTIC[name](tree, nd.cost_capacity)
        assert before == (
            nodes_of(tree),
            edge_set(tree),
            [d["edge_cap"] for *_, d in tree.edges(data=True)],
        )
        assert_valid_solution(solution, cost, nodes_of(tree))
        assert cost == nd.network_cost(nd.cost_capacity, solution)
        assert cost <= nd.network_cost(nd.cost_capacity, tree)


@pytest.mark.parametrize("name", ["LS", "VSLS"])
def test_cycle_move_local_optimum(name, small_trees):
    for tree in small_trees:
        solution, cost = DETERMINISTIC[name](tree, nd.cost_capacity)
        assert_local_optimum(solution, cost, cycle_move_neighbours)


@pytest.mark.parametrize("name", ["ET", "NET", "VSET"])
def test_edge_turn_local_optimum(name, small_trees):
    for tree in small_trees:
        solution, cost = DETERMINISTIC[name](tree, nd.cost_capacity)
        assert_local_optimum(solution, cost, edge_turn_neighbours)


def test_hvs_never_worse_than_its_lower_level_heuristic(small_trees, mixed_tree):
    for tree in [*small_trees, mixed_tree]:
        assert (
            nd.high_valency_shuffle_local_search(tree, nd.cost_capacity)[1]
            <= nd.local_search(tree, nd.cost_capacity)[1]
        )
        assert (
            nd.high_valency_shuffle_edge_turn(tree, nd.cost_capacity)[1]
            <= nd.edge_turn(tree, nd.cost_capacity)[1]
        )


def test_reduced_edge_turn_with_all_nodes_equals_edge_turn(small_trees):
    for tree in small_trees:
        full, cost = nd.edge_turn(tree, nd.cost_capacity)
        reduced, cost_reduced = nd.edge_turn_closest(tree, nd.cost_capacity, len(tree))
        assert edge_set(reduced) == edge_set(full)
        assert math.isclose(cost_reduced, cost, rel_tol=COST_RTOL)


def test_cycle_move_candidates_are_trees(small_trees):
    tree = small_trees[0]
    for edges in cycle_move_neighbours(tree):
        assert is_spanning_tree(list(tree.nodes), edges)


def test_edge_turn_candidates(small_trees):
    """Removing an edge of an n-node tree gives n reconnections (|A| + |B|), all of them trees,
    one of which re-adds the removed edge in each component's enumeration."""
    tree = small_trees[1]
    for edge in tree.edges:
        candidates = list(_edge_turn_candidates(tree, edge))
        assert len(candidates) == len(tree)
        assert sum(edge_set(c) == edge_set(tree) for c in candidates) == 2
        for c in candidates:
            assert is_spanning_tree(list(tree.nodes), list(c.edges))


def high_valency_node(tree):
    return next(n for n, d in tree.degree if d > 2)


def test_high_valency_transfer_to_a_neighbour_keeps_a_tree(small_trees, mixed_tree):
    for tree in [*small_trees, mixed_tree]:
        if max(d for _, d in tree.degree) <= 2:
            continue
        node = high_valency_node(tree)
        target = next(iter(tree[node]))
        result = high_valency_transfer(tree, node, target, None)
        assert is_spanning_tree(list(tree.nodes), list(result.edges))
        assert list(result[node]) == [target]
        assert result.degree(target) == tree.degree(target) + tree.degree(node) - 1


def test_high_valency_transfer_to_a_non_neighbour():
    """Node 1 has neighbours 2, 3, 4; node 4 continues to 9 and 9 to 5.

    Target 9 (adjacent to the neighbour 4): node 1 is isolated and reattached to its nearest
    node; the result is a tree. Target 5 (two steps away): the transferred edges and the
    reattachment close one cycle, which the HVS repair then breaks.
    """
    nodes = [(1, (0.0, 0.0), -5.0)] + [(i, (float(i), 1.0), 1.0) for i in (2, 3, 4)]
    nodes += [(9, (0.5, 0.5), 1.0), (5, (0.6, 0.9), 1.0)]
    graph = nd.build_network(nodes)
    graph.add_edges_from([(1, 2), (1, 3), (1, 4), (4, 9), (9, 5)])
    nearest = nearest_nodes(nd.complete_graph(graph), 1)
    assert nearest == [9, 5, 2, 3]

    result = high_valency_transfer(graph, 1, 9, nearest[0])
    assert edge_set(result) == {frozenset(e) for e in [(9, 2), (9, 3), (4, 9), (9, 5), (9, 1)]}
    assert is_spanning_tree(list(graph.nodes), list(result.edges))

    result = high_valency_transfer(graph, 1, 5, nearest[0])
    assert edge_set(result) == {
        frozenset(e) for e in [(5, 2), (5, 3), (5, 4), (4, 9), (9, 5), (9, 1)]
    }
    assert [sorted(c) for c in nx.cycle_basis(result)] == [[4, 5, 9]]
    assert list(result[1]) == [9]

    # a neighbour as target: no reattachment, the node keeps its edge to the target
    result = high_valency_transfer(graph, 1, 4, nearest[0])
    assert edge_set(result) == {frozenset(e) for e in [(4, 2), (4, 3), (1, 4), (4, 9), (9, 5)]}


def brute_force_optimum(tree):
    """Independent exhaustive search over all spanning trees of the complete graph."""
    nodes = nodes_of(tree)
    labels = [n for n, *_ in nodes]
    best = None
    for edges in itertools.combinations(itertools.combinations(labels, 2), len(labels) - 1):
        if is_spanning_tree(labels, edges):
            cost = tree_cost(nodes, edges)
            if best is None or cost < best[0]:
                best = (cost, frozenset(frozenset(e) for e in edges))
    return best


def test_exact_enumeration_matches_brute_force(small_trees, mixed_tree):
    for tree in [t for t in small_trees if len(t) <= 6] + [mixed_tree]:
        solution, cost = nd.optimal_from_prufer_sequence(tree, nd.cost_capacity)
        best_cost, best_edges = brute_force_optimum(tree)
        assert edge_set(solution) == best_edges  # optimal topology
        assert math.isclose(cost, best_cost, rel_tol=COST_RTOL)  # optimal objective value
        assert_valid_solution(solution, cost, nodes_of(tree))
        for fn in DETERMINISTIC.values():
            assert fn(tree, nd.cost_capacity)[1] >= cost * (1 - COST_RTOL)


def test_exact_enumeration_tiny_known_optimum():
    """Three collinear nodes: the path through the middle node is optimal."""
    graph = nd.build_network([(1, (1.0, 0.0), 1.0), (2, (2.0, 0.0), 1.0), (0, (0.0, 0.0), -2.0)])
    solution, cost = nd.optimal_from_prufer_sequence(graph, nd.cost_capacity)
    assert edge_set(solution) == {frozenset((0, 1)), frozenset((1, 2))}
    assert math.isclose(cost, 2.0**0.6 + 1.0, rel_tol=1e-15)
    with pytest.raises(ValueError):
        nd.optimal_from_prufer_sequence(nd.build_network([(0, (0.0, 0.0), 0.0)]), nd.cost_capacity)


def test_exact_enumeration_two_nodes():
    graph = nd.build_network([(1, (0.0, 0.0), 2.0), (0, (0.0, 2.0), -2.0)])
    solution, cost = nd.optimal_from_prufer_sequence(graph, nd.cost_capacity)
    assert edge_set(solution) == {frozenset((0, 1))}
    assert math.isclose(cost, 2.0 * 2.0**0.6, rel_tol=1e-15)


def test_algorithm_registry():
    assert nd.get_algorithm("VSET").function is nd.high_valency_shuffle_edge_turn
    assert nd.get_algorithm("shuffle_local").abbreviation == "VSLS"
    assert nd.get_algorithm("ret-9").key == "edge_9"
    assert {a.key for a in nd.ALGORITHMS.values() if a.time_budgeted} == {"tabu", "vns"}
    with pytest.raises(KeyError):
        nd.get_algorithm("unknown")


def test_small_instance_generator_count():
    assert len(small_instances()) == 8


def test_optimal_value_does_not_imply_optimal_topology():
    """Two mirror-image trees share the optimal objective value but not the topology.

    Equality with a stored optimal topology (what "percent optimal" counts) is stricter than
    equality of the optimal objective value.
    """
    nodes = [
        (1, (1.0, 1.0), 1.0),
        (2, (1.0, -1.0), 1.0),
        (3, (3.0, 0.0), 1.0),
        (0, (0.0, 0.0), -3.0),
    ]
    solution, cost = nd.optimal_from_prufer_sequence(nd.build_network(nodes), nd.cost_capacity)
    assert edge_set(solution) == {frozenset((0, 1)), frozenset((0, 2)), frozenset((1, 3))}

    mirror = nd.build_network(nodes)
    mirror.add_edges_from([(0, 1), (0, 2), (2, 3)])
    mirror = nd.calculate_flows(mirror)
    mirror_cost = nd.network_cost(nd.cost_capacity, mirror)
    assert mirror_cost == cost  # same optimal objective value (bitwise, by symmetry)
    assert edge_set(mirror) != edge_set(solution)  # but a different topology
