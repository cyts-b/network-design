"""Metaheuristics: Variable Neighbourhood Search, Tabu Search and High Valency Shuffle.

Every function takes a spanning tree with flows and a cost function and returns
``(tree, cost)``. The input graph is never modified.

VNS and Tabu Search stop on a wall-clock budget equal to 10 times the run time of an
initial :func:`~network_design.heuristics.local_search` on the same input, so their results
depend on the speed and load of the machine. VNS and the Delta-Change-based methods draw
random numbers from the global :mod:`random` module unless an ``rng`` is passed.
"""

import random
import time
from operator import itemgetter

import networkx as nx

from .heuristics import (
    delta_change,
    edge_turn,
    edge_turn_closest,
    local_search,
)
from .network import calculate_flows, complete_graph, network_cost

#: Wall-clock budget of VNS and Tabu Search, in multiples of the initial Local Search time.
TIME_BUDGET_FACTOR = 10
#: Length of the tabu list.
TABU_LIST_LENGTH = 7
#: Largest VNS neighbourhood index declared (see :func:`vns`).
VNS_K_MAX = 5
#: Number of nearest nodes tried as targets of a high-valency transfer.
HVS_TARGETS = 4


def vns(input_graph, cost_function, rng=None):
    """Variable Neighbourhood Search (VNS).

    1. Local Search from the input gives the incumbent; its run time ``t_LS`` sets the
       budget ``10 * t_LS``.
    2. Until the budget is spent: shake the incumbent by one random cycle move (a random node
       and a random non-adjacent node are joined, and the cheapest tree obtained by removing
       another edge of the cycle is kept); run Local Search from it; accept the result if its
       cost is strictly lower than the incumbent's.

    The neighbourhood index is reset to ``k = 1`` before every shake and is never increased,
    so every shake is a single cycle move (``k_max = 5`` is declared but not reached).

    After Brimberg et al. (2003), http://dx.doi.org/10.1287/opre.51.2.228.12786.

    Args:
        rng: source of ``choice``; default the global :mod:`random` module (unseeded).
    """
    rng = random if rng is None else rng

    start = time.time()
    candidate_graph, best_cost = local_search(input_graph, cost_function)
    end = time.time()

    k_max = VNS_K_MAX
    time_stopped = TIME_BUDGET_FACTOR * (end - start)

    full_graph = complete_graph(input_graph)
    nodes_i = list(candidate_graph.nodes())

    continue_k = False
    start_full = time.time()

    while time.time() - start_full < time_stopped:
        if not continue_k:
            k = 1
        else:
            k = k + 1

        intermediate_graph = candidate_graph.copy()
        nodes_done = []

        # Shake: create and break a cycle k times
        for _ in range(k):
            works = True
            # Draw node pairs until one is not adjacent and not already used
            while works:
                nodes_i_it = nodes_i.copy()
                node1 = rng.choice(nodes_i_it)
                for neighbour in list(candidate_graph.neighbors(node1)):
                    nodes_i_it.remove(neighbour)

                node2 = rng.choice(nodes_i_it)
                while node2 == node1 or {node1, node2} in nodes_done:
                    node2 = rng.choice(nodes_i_it)
                    if node2 == node1 and [node2] == nodes_i_it:
                        works = False
                        break
                if not works:
                    # node1 is adjacent to every other node: draw again
                    works = True
                    continue

                intermediate_graph.add_edge(node1, node2, weight=full_graph[node1][node2]["weight"])
                edges_cycle = nx.find_cycle(intermediate_graph)
                try:
                    edges_cycle.remove((node1, node2))
                except ValueError:
                    edges_cycle.remove((node2, node1))

                # Keep the cheapest tree obtained from the cycle
                pot_graphs = []
                for edge_remove in edges_cycle:
                    candidate = intermediate_graph.copy()
                    candidate.remove_edge(*edge_remove)
                    candidate = calculate_flows(candidate)
                    pot_graphs.append((network_cost(cost_function, candidate), candidate))
                pot_graphs.sort(key=lambda x: x[0])
                candidate_graph_new = pot_graphs[0][1]

                nodes_done.append({node1, node2})
                works = False

        candidate_graph_end, new_cost = local_search(candidate_graph_new, cost_function)

        if new_cost < best_cost:
            candidate_graph = candidate_graph_end.copy()
            continue_k = False
            best_cost = new_cost

        if k + 1 >= k_max:
            continue_k = False

    return candidate_graph, best_cost


def tabu(input_graph, cost_function):
    """Tabu Search.

    1. Local Search from the input gives the incumbent; its run time ``t_LS`` sets the
       budget ``10 * t_LS``.
    2. Until the budget is spent: evaluate every cycle move of the current solution (add any
       absent edge of the complete graph, remove any other edge of the cycle), except moves
       on the tabu list; move to the cheapest, even if it is more expensive; put the move
       (added edge, removed edge) at the front of the tabu list, which holds the last 7
       moves; a move is tabu in either direction. The cheapest solution visited is returned.

    On very small networks (e.g. three nodes) every move can become tabu; the search then
    stops with a :class:`RuntimeError`.

    After Brimberg et al. (2003), http://dx.doi.org/10.1287/opre.51.2.228.12786.
    """
    start = time.time()
    best_graph, best_cost = local_search(input_graph, cost_function)
    end = time.time()
    local_time = end - start

    time_stopped = TIME_BUDGET_FACTOR * local_time
    length_tabu = TABU_LIST_LENGTH

    candidate_graph = best_graph.copy()
    full_graph = complete_graph(candidate_graph)

    tabu_list = []
    start_full = time.time()

    while time.time() - start_full < time_stopped:
        sets_complete = [set(x) for x in full_graph.edges()]
        sets_candidate = [set(x) for x in candidate_graph.edges()]

        # Edges that can be added
        edges_not_there = [tuple(x) for x in sets_complete if x not in sets_candidate]

        results = []
        for edge_add in edges_not_there:
            intermediate_graph = candidate_graph.copy()
            intermediate_graph.add_edge(
                edge_add[0], edge_add[1], weight=full_graph[edge_add[0]][edge_add[1]]["weight"]
            )

            edges_cycle = nx.find_cycle(intermediate_graph)
            try:
                edges_cycle.remove((edge_add[0], edge_add[1]))
            except ValueError:
                edges_cycle.remove((edge_add[1], edge_add[0]))

            for edge_remove in edges_cycle:
                if (set(edge_add), set(edge_remove)) in tabu_list or (
                    set(edge_remove),
                    set(edge_add),
                ) in tabu_list:
                    continue

                candidate = intermediate_graph.copy()
                candidate.remove_edge(*edge_remove)
                candidate = calculate_flows(candidate)
                new_cost = network_cost(cost_function, candidate)
                results.append([new_cost, candidate, edge_add, edge_remove])

        if not results:
            raise RuntimeError(
                "Tabu Search: every move of the current solution is tabu "
                "(the network is too small for a tabu list of length 7)"
            )
        # Move to the best non-tabu neighbour, improving or not
        results.sort(key=lambda x: x[0])
        candidate_graph = results[0][1].copy()

        tabu_list.insert(0, (set(results[0][2]), set(results[0][3])))
        tabu_list = tabu_list[:length_tabu]

        if results[0][0] < best_cost:
            best_graph = results[0][1].copy()
            best_cost = results[0][0]

    return best_graph, best_cost


def nearest_nodes(full_graph, node, n=HVS_TARGETS):
    """The ``n`` nodes nearest to ``node`` (by edge ``weight`` of the complete graph).

    Ties keep the node order of the complete graph.
    """
    sorted_dist = [(x[0], x[1]["weight"]) for x in dict(full_graph[node]).items()]
    sorted_dist.sort(key=itemgetter(1))
    return [x[0] for x in sorted_dist][:n]


def high_valency_transfer(graph, node, target, nearest):
    """Transfer all edges of a high-valency ``node`` to ``target`` (one HVS move, before repair).

    Every edge ``(node, x)`` with ``x != target`` is replaced by ``(target, x)``. If ``node``
    is left without edges (``target`` was not its neighbour), it is reattached to
    ``nearest``, its nearest node. The result may contain one cycle.

    Returns:
        A new graph; ``graph`` is not modified.
    """
    intermediate_graph = graph.copy()
    for to_reconnect in list(intermediate_graph[node]):
        if to_reconnect != target:
            intermediate_graph.add_edge(target, to_reconnect)
            intermediate_graph.remove_edge(node, to_reconnect)

    # Reattach an isolated node to its nearest node
    if len(list(intermediate_graph[node])) == 0:
        intermediate_graph.add_edge(nearest, node)
    return intermediate_graph


def high_valency_shuffle(input_graph, cost_function, heuristic):
    """High Valency Shuffle (HVS) around a lower-level heuristic.

    1. ``heuristic`` from the input gives the incumbent.
    2. For every high-valency node of the incumbent (degree > 2, in node order) and each of
       its 4 nearest nodes (Euclidean) as target: transfer the node's edges to the target
       (:func:`high_valency_transfer`; an isolated node is reattached to its nearest node).
       If this closes a cycle, each edge of the cycle is removed in turn. Every resulting
       tree is improved by ``heuristic``.
    3. If the cheapest result is strictly cheaper than the incumbent, it becomes the
       incumbent and step 2 is repeated; otherwise the incumbent is returned.

    Args:
        heuristic: lower-level heuristic ``heuristic(graph, cost_function) -> (graph, cost)``,
            e.g. :func:`~network_design.heuristics.local_search`.
    """
    candidate_graph, best_cost = heuristic(input_graph, cost_function)

    full_graph = complete_graph(input_graph)

    better_found = True
    while better_found:
        better_found = False
        results = [[best_cost, candidate_graph]]

        high_valency = [(x[0], x[1]) for x in list(candidate_graph.degree) if x[1] > 2]

        for node, _degree in high_valency:
            targets = nearest_nodes(full_graph, node)

            for target in targets:
                intermediate_graph = high_valency_transfer(
                    candidate_graph, node, target, targets[0]
                )

                try:
                    edges_cycle = nx.find_cycle(intermediate_graph)
                    for edge_remove in edges_cycle:
                        candidate = intermediate_graph.copy()
                        candidate.remove_edge(*edge_remove)
                        candidate = calculate_flows(candidate)
                        improved, new_cost = heuristic(candidate, cost_function)
                        results.append([new_cost, improved])

                except nx.NetworkXNoCycle:
                    candidate = calculate_flows(intermediate_graph)
                    improved, new_cost = heuristic(candidate, cost_function)
                    results.append([new_cost, improved])

        results.sort(key=lambda x: x[0])

        if results[0][0] < best_cost:
            best_cost = results[0][0]
            candidate_graph = results[0][1].copy()
            better_found = True

    return candidate_graph, best_cost


def high_valency_shuffle_local_search(input_graph, cost_function):
    """VSLS: High Valency Shuffle with Local Search (:func:`high_valency_shuffle`)."""
    return high_valency_shuffle(input_graph, cost_function, local_search)


def high_valency_shuffle_edge_turn(input_graph, cost_function):
    """VSET: High Valency Shuffle with Edge Turn (:func:`high_valency_shuffle`)."""
    return high_valency_shuffle(input_graph, cost_function, edge_turn)


def high_valency_shuffle_delta_change(input_graph, cost_function, rng=None):
    """VSDC: High Valency Shuffle with Delta Change (:func:`high_valency_shuffle`).

    Every Delta Change run shuffles its node order
    (:func:`~network_design.heuristics.delta_change`).
    """

    def heuristic(graph, cost_function):
        return delta_change(graph, cost_function, rng=rng)

    return high_valency_shuffle(input_graph, cost_function, heuristic)


def high_valency_shuffle_edge_turn_closest(input_graph, cost_function, n_neighbours):
    """VSRET-ne: High Valency Shuffle with Reduced Edge Turn
    (:func:`~network_design.heuristics.edge_turn_closest` with ``n_neighbours`` = *ne*)."""

    def heuristic(graph, cost_function):
        return edge_turn_closest(graph, cost_function, n_neighbours)

    return high_valency_shuffle(input_graph, cost_function, heuristic)
