"""Functional and invariant tests of the stochastic and time-budgeted methods.

DC, NDC and VSDC shuffle the node order; VNS draws random node pairs; VNS and Tabu stop on a
wall-clock budget of 10 times the time of their initial Local Search. These tests control the
random generator (``rng`` argument or a seeded global generator) and, where useful, replace the
clock seen by the module with a deterministic counter. They check feasibility, objective
consistency, termination and method-specific properties; they do not reproduce the published
stochastic results, which depend on unseeded generators and machine speed.
"""

import random
import time

import pytest
from checks import COST_RTOL, assert_valid_solution, edge_set, nodes_of
from test_algorithms import assert_local_optimum, cycle_move_neighbours

import network_design as nd
import network_design.metaheuristics as meta


class CountingClock:
    """Stand-in for the ``time`` module: every call to ``time()`` advances by one second."""

    def __init__(self):
        self.now = 0.0
        self.calls = 0

    def time(self):
        self.calls += 1
        self.now += 1.0
        return self.now


class ScriptedClock:
    """Stand-in for the ``time`` module returning a fixed sequence of times."""

    def __init__(self, times):
        self.times = iter(times)

    def time(self):
        return next(self.times)


@pytest.fixture
def counting_clock(monkeypatch):
    clock = CountingClock()
    monkeypatch.setattr(meta, "time", clock)
    return clock


def record_local_search(monkeypatch):
    """Record the input and output of every Local Search run inside the metaheuristics."""
    calls = []
    original = meta.local_search

    def wrapper(graph, cost_function):
        result = original(graph, cost_function)
        calls.append((graph, result))
        return result

    monkeypatch.setattr(meta, "local_search", wrapper)
    return calls


DC_METHODS = {
    "DC": nd.delta_change,
    "NDC": nd.delta_change_recursive,
    "VSDC": nd.high_valency_shuffle_delta_change,
}


@pytest.mark.parametrize("name", DC_METHODS)
def test_delta_change_family_valid_and_locally_optimal(name, small_trees, mixed_tree):
    for k, tree in enumerate([*small_trees[:5], mixed_tree]):
        solution, cost = DC_METHODS[name](tree, nd.cost_capacity, rng=random.Random(k))
        assert_valid_solution(solution, cost, nodes_of(tree))
        assert cost == nd.network_cost(nd.cost_capacity, solution)
        assert cost <= nd.network_cost(nd.cost_capacity, tree)
        # first descent stops after a full pass without improvement: no cycle move improves
        assert_local_optimum(solution, cost, cycle_move_neighbours)


@pytest.mark.parametrize("name", DC_METHODS)
def test_delta_change_family_reproducible_with_seed(name, small_trees):
    tree = small_trees[3]
    a = DC_METHODS[name](tree, nd.cost_capacity, rng=random.Random(11))
    b = DC_METHODS[name](tree, nd.cost_capacity, rng=random.Random(11))
    assert edge_set(a[0]) == edge_set(b[0]) and a[1] == b[1]


def test_delta_change_uses_global_generator_by_default(small_trees):
    tree = small_trees[5]
    random.seed(2021)
    a = nd.delta_change(tree, nd.cost_capacity)
    state = random.getstate()
    random.seed(2021)
    b = nd.delta_change(tree, nd.cost_capacity)
    assert edge_set(a[0]) == edge_set(b[0]) and a[1] == b[1]
    assert random.getstate() == state  # one shuffle drawn from the global generator


def test_delta_change_shuffles_node_order_once():
    """DC draws exactly one permutation of the node list per call."""

    class Recorder(random.Random):
        shuffles = 0

        def shuffle(self, x):
            Recorder.shuffles += 1
            super().shuffle(x)

    tree = nd.starting_tree(nd.instances.random_instance(6, random.Random(5)))
    nd.delta_change(tree, nd.cost_capacity, rng=Recorder(1))
    assert Recorder.shuffles == 1


def test_vsdc_not_worse_than_its_initial_delta_change(small_trees):
    for k, tree in enumerate(small_trees[:4]):
        dc_cost = nd.delta_change(tree, nd.cost_capacity, rng=random.Random(k))[1]
        vsdc_cost = nd.high_valency_shuffle_delta_change(
            tree, nd.cost_capacity, rng=random.Random(k)
        )[1]
        assert vsdc_cost <= dc_cost


def test_vns_budget_and_single_move_shakes(small_trees, counting_clock, monkeypatch):
    """With a counting clock, Local Search 'takes' 1 s, so the budget is 10 s and the loop
    runs 9 iterations. Every shake is one cycle move (k = 1) from the incumbent."""
    calls = record_local_search(monkeypatch)
    tree = small_trees[6]
    solution, cost = nd.vns(tree, nd.cost_capacity, rng=random.Random(3))

    assert len(calls) == 1 + 9
    assert_valid_solution(solution, cost, nodes_of(tree))
    incumbent, best = calls[0][1]
    assert cost <= best
    for shaken, (result, result_cost) in calls[1:]:
        # exactly one edge exchanged relative to the incumbent at that time (d1 = 1)
        assert len(edge_set(shaken) ^ edge_set(incumbent)) == 2
        if result_cost < best:
            incumbent, best = result, result_cost
    assert edge_set(solution) == edge_set(incumbent) and cost == best
    assert_local_optimum(solution, cost, cycle_move_neighbours)


def test_vns_reproducible_with_seed_and_clock(small_trees, monkeypatch):
    tree = small_trees[4]
    results = []
    for _ in range(2):
        monkeypatch.setattr(meta, "time", CountingClock())
        results.append(nd.vns(tree, nd.cost_capacity, rng=random.Random(9)))
    assert edge_set(results[0][0]) == edge_set(results[1][0]) and results[0][1] == results[1][1]


def test_tabu_budget_and_moves(small_trees, counting_clock, monkeypatch):
    calls = record_local_search(monkeypatch)
    tree = small_trees[6]
    solution, cost = nd.tabu(tree, nd.cost_capacity)
    assert len(calls) == 1  # Local Search only for the initial solution
    # clock calls: 2 around Local Search, 1 at the start of the budget, 10 loop checks
    assert counting_clock.calls == 13
    assert_valid_solution(solution, cost, nodes_of(tree))
    assert cost <= calls[0][1][1]


def three_node_network():
    return nd.build_network([(1, (0.0, 0.0), 1.0), (2, (1.0, 0.1), 2.0), (0, (0.4, 1.0), -3.0)])


def test_tabu_accepts_non_improving_moves(monkeypatch):
    """On three nodes the forced tabu moves visit all three trees in three iterations, moving
    away from the Local Search optimum; the cheapest tree visited is returned."""
    graph = three_node_network()
    tree = nd.starting_tree(graph)
    # Local Search 'takes' 1 s (budget 10 s); loop checks at 1, 2, 3 s, then 10 s ends the run
    monkeypatch.setattr(meta, "time", ScriptedClock([0.0, 1.0, 0.0, 1.0, 2.0, 3.0, 10.0]))
    visited = []
    original = meta.calculate_flows

    def spy(g):
        out = original(g)
        visited.append(edge_set(out))
        return out

    monkeypatch.setattr(meta, "calculate_flows", spy)
    solution, cost = nd.tabu(tree, nd.cost_capacity)
    assert len(set(visited)) == 3
    optimum, optimum_cost = nd.optimal_from_prufer_sequence(graph, nd.cost_capacity)
    assert edge_set(solution) == edge_set(optimum)
    assert abs(cost - optimum_cost) <= COST_RTOL * optimum_cost


def test_tabu_stops_when_every_move_is_tabu(counting_clock):
    with pytest.raises(RuntimeError, match="every move"):
        nd.tabu(nd.starting_tree(three_node_network()), nd.cost_capacity)


@pytest.mark.parametrize("method", [nd.vns, nd.tabu])
def test_wall_clock_termination(method, small_trees, monkeypatch):
    """Real clock: the run ends within the initial Local Search time plus its 10-fold budget
    plus one final iteration (generous allowance for scheduling)."""
    ls_times = []
    original = meta.local_search

    def timed(graph, cost_function):
        start = time.perf_counter()
        result = original(graph, cost_function)
        ls_times.append(time.perf_counter() - start)
        return result

    monkeypatch.setattr(meta, "local_search", timed)
    tree = small_trees[5]
    start = time.perf_counter()
    solution, cost = method(tree, nd.cost_capacity)
    elapsed = time.perf_counter() - start
    budget = 10 * ls_times[0]
    longest_iteration = max(ls_times) if method is nd.vns else budget
    assert elapsed <= ls_times[0] + budget + longest_iteration + 0.5
    assert_valid_solution(solution, cost, nodes_of(tree))
