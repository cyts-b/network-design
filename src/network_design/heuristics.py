"""Local-improvement heuristics for minimum-cost trees.

Every function takes a spanning tree with flows (for example from
:func:`network_design.network.starting_tree`) and a cost function, and returns
``(tree, cost)``. The input graph is never modified.

Neighbourhoods
--------------
*Cycle moves* (LS, DC, NDC): add an edge of the complete graph between a node and a
non-neighbour, which closes a cycle, then remove one of the other edges of the cycle.

*Edge-turn moves* (ET, NET, RET): remove one tree edge, which splits the tree into two
components, then reconnect them by joining the end of the removed edge in one component to
any node of the other component.

Acceptance
----------
A candidate is accepted only if its recomputed cost is strictly lower than the incumbent's.
Steepest-descent methods (LS, ET, NET, RET) collect all strictly improving candidates of one
pass and move to the cheapest; ties keep the candidate found first. First-descent methods
(DC, NDC) move to the first strictly improving candidate and restart the pass.
"""

import random
from operator import itemgetter

import networkx as nx

from .network import calculate_flows, complete_graph, network_cost


def _cycle_edges_without(graph, u, v):
    """Edges of the unique cycle of ``graph`` except the edge ``(u, v)`` that closed it."""
    edges_cycle = nx.find_cycle(graph)
    try:
        edges_cycle.remove((u, v))
    except ValueError:
        edges_cycle.remove((v, u))
    return edges_cycle


def local_search(input_graph, cost_function):
    """Local Search (LS): steepest descent over cycle moves.

    For every node ``i`` (in node order) and every node ``j`` not adjacent to ``i`` (in node
    order), the edge ``(j, i)`` is added and each other edge of the resulting cycle is removed
    in turn. All strictly improving candidates of a pass are collected, and the cheapest
    becomes the incumbent. The search stops when a pass finds no improvement.

    After Brimberg et al. (2003), http://dx.doi.org/10.1287/opre.51.2.228.12786.
    """
    full_graph = complete_graph(input_graph)
    nodes_i = list(input_graph.nodes())

    better_found = True
    candidate_graph = input_graph.copy()

    while better_found:
        best_cost = network_cost(cost_function, candidate_graph)
        better_found = False

        results = [[best_cost, candidate_graph.copy()]]

        for node_i in nodes_i:
            # Nodes not yet connected to node_i
            nodes_ij = list(full_graph[node_i])
            for neighbour in list(candidate_graph.neighbors(node_i)):
                nodes_ij.remove(neighbour)

            for node_j in nodes_ij:
                intermediate_graph = candidate_graph.copy()
                intermediate_graph.add_edge(
                    node_j, node_i, weight=full_graph[node_j][node_i]["weight"]
                )

                for edge_remove in _cycle_edges_without(intermediate_graph, node_j, node_i):
                    candidate = intermediate_graph.copy()
                    candidate.remove_edge(*edge_remove)
                    candidate = calculate_flows(candidate)

                    new_cost = network_cost(cost_function, candidate)
                    if new_cost < best_cost:
                        results.append([new_cost, candidate])

        if len(results) > 1:
            better_found = True
            results.sort(key=lambda x: x[0])
        candidate_graph = results[0][1]

    return candidate_graph, network_cost(cost_function, candidate_graph)


def delta_change(input_graph, cost_function, rng=None):
    """Delta Change (DC): first descent over cycle moves, in a random node order.

    The node order is shuffled once per call (``random.shuffle``); every pass then follows
    that order. All non-adjacent nodes are considered as partners (no restriction to the
    closest nodes). The first strictly improving candidate becomes the incumbent and the
    pass restarts; the search stops when a full pass finds no improvement.

    After Rothfarb et al. (1970), https://doi.org/10.1287/opre.18.6.992, with the
    randomised node order of André et al. (2013), https://doi.org/10.1016/j.ejor.2013.02.036.

    Args:
        rng: source of the shuffle, an object with a ``shuffle`` method. Default: the
            global :mod:`random` module (unseeded unless the caller seeds it).
    """
    rng = random if rng is None else rng
    full_graph = complete_graph(input_graph)

    nodes_i = list(input_graph.nodes())
    rng.shuffle(nodes_i)

    better_found = True
    candidate_graph = input_graph.copy()

    while better_found:
        better_found = False
        best_cost = network_cost(cost_function, candidate_graph)

        for node_i in nodes_i:
            nodes_ij = list(full_graph[node_i])
            for neighbour in list(candidate_graph.neighbors(node_i)):
                nodes_ij.remove(neighbour)

            for node_j in nodes_ij:
                intermediate_graph = candidate_graph.copy()
                intermediate_graph.add_edge(
                    node_j, node_i, weight=full_graph[node_j][node_i]["weight"]
                )

                for edge_remove in _cycle_edges_without(intermediate_graph, node_j, node_i):
                    candidate = intermediate_graph.copy()
                    candidate.remove_edge(*edge_remove)
                    candidate = calculate_flows(candidate)

                    new_cost = network_cost(cost_function, candidate)
                    if new_cost < best_cost:
                        candidate_graph = candidate.copy()
                        best_cost = new_cost
                        better_found = True
                        break

                if better_found:
                    break
            if better_found:
                break

    return candidate_graph, network_cost(cost_function, candidate_graph)


def delta_change_recursive(input_graph, cost_function, recursion_level=2, rng=None):
    """Nested Delta Change (NDC): Delta Change with nested searches.

    As :func:`delta_change` (one shuffled node order, first descent), but for every
    non-improving candidate a nested first-descent pass of depth ``recursion_level - 1`` is
    run from that candidate. An improving nested result is accepted like an ordinary
    improving move, so one step can reach solutions ``recursion_level`` moves away.
    The nested passes use the unshuffled node order. The published runs use
    ``recursion_level=2``.

    Args:
        rng: source of the shuffle; default the global :mod:`random` module.
    """
    rng = random if rng is None else rng
    full_graph = complete_graph(input_graph)
    nodes_i = list(input_graph.nodes())
    rng.shuffle(nodes_i)

    better_found = True
    candidate_graph = input_graph.copy()

    while better_found:
        better_found = False
        best_cost = network_cost(cost_function, candidate_graph)

        for node_i in nodes_i:
            nodes_ij = list(full_graph[node_i])
            for neighbour in list(candidate_graph.neighbors(node_i)):
                nodes_ij.remove(neighbour)

            for node_j in nodes_ij:
                intermediate_graph = candidate_graph.copy()
                intermediate_graph.add_edge(
                    node_j, node_i, weight=full_graph[node_j][node_i]["weight"]
                )

                for edge_remove in _cycle_edges_without(intermediate_graph, node_j, node_i):
                    candidate = intermediate_graph.copy()
                    candidate.remove_edge(*edge_remove)
                    candidate = calculate_flows(candidate)

                    new_cost = network_cost(cost_function, candidate)
                    if new_cost < best_cost:
                        candidate_graph = candidate.copy()
                        best_cost = new_cost
                        better_found = True
                        break

                    if recursion_level > 1:
                        nested, nested_cost = _delta_change_nested(
                            candidate, cost_function, recursion_level - 1
                        )
                        if nested_cost < best_cost:
                            candidate_graph = nested.copy()
                            best_cost = nested_cost
                            better_found = True
                            break

                if better_found:
                    break
            if better_found:
                break

    return candidate_graph, network_cost(cost_function, candidate_graph)


def _delta_change_nested(input_graph, cost_function, recursion_level):
    """One first-descent pass of :func:`delta_change_recursive` (unshuffled node order).

    Returns the first improving candidate found (or nested result), else the input.
    """
    full_graph = complete_graph(input_graph)
    nodes_i = list(input_graph.nodes())

    candidate_graph = input_graph.copy()
    better_found = False
    best_cost = network_cost(cost_function, candidate_graph)

    for node_i in nodes_i:
        nodes_ij = list(full_graph[node_i])
        for neighbour in list(candidate_graph.neighbors(node_i)):
            nodes_ij.remove(neighbour)

        for node_j in nodes_ij:
            intermediate_graph = candidate_graph.copy()
            intermediate_graph.add_edge(node_j, node_i, weight=full_graph[node_j][node_i]["weight"])

            for edge_remove in _cycle_edges_without(intermediate_graph, node_j, node_i):
                candidate = intermediate_graph.copy()
                candidate.remove_edge(*edge_remove)
                candidate = calculate_flows(candidate)

                new_cost = network_cost(cost_function, candidate)
                if new_cost < best_cost:
                    candidate_graph = candidate.copy()
                    best_cost = new_cost
                    better_found = True
                    break

                if recursion_level > 1:
                    nested, nested_cost = _delta_change_nested(
                        candidate, cost_function, recursion_level - 1
                    )
                    if nested_cost < best_cost:
                        candidate_graph = nested.copy()
                        best_cost = nested_cost
                        better_found = True
                        break

            if better_found:
                break
        if better_found:
            break

    return candidate_graph, network_cost(cost_function, candidate_graph)


def _edge_turn_candidates(candidate_graph, edge, connected_nodes=None):
    """Yield the edge-turn candidates (without flows) obtained by removing ``edge``.

    For each of the two components (in :func:`networkx.connected_components` order), the end
    of the removed edge outside the component is joined to each node of the component.
    ``connected_nodes(term, component)`` may restrict the nodes tried in a component.
    """
    intermediate_graph = candidate_graph.copy()
    intermediate_graph.remove_edge(*edge)
    for component in list(nx.connected_components(intermediate_graph)):
        connected = list(component)
        # The end of the removed edge that is not in this component
        term = edge[0] if edge[0] not in connected else edge[1]
        if connected_nodes is not None:
            connected = connected_nodes(term, connected)
        for comp in connected:
            candidate = intermediate_graph.copy()
            candidate.add_edge(term, comp)
            yield candidate


def edge_turn(input_graph, cost_function):
    """Edge Turn (ET): steepest descent over edge-turn moves.

    Every tree edge (in edge iteration order) is removed in turn; the two components are
    reconnected in every possible way through the removed edge's ends. All strictly
    improving candidates are collected and the cheapest becomes the incumbent. The search
    stops when a pass finds no improvement.

    After Heijnen et al. (2020), https://doi.org/10.1002/sys.21492.
    """
    better_found = True
    candidate_graph = input_graph.copy()

    while better_found:
        better_found = False
        best_cost = network_cost(cost_function, candidate_graph)
        results = [[best_cost, candidate_graph.copy()]]

        for edge in candidate_graph.edges:
            for candidate in _edge_turn_candidates(candidate_graph, edge):
                candidate = calculate_flows(candidate)
                new_cost = network_cost(cost_function, candidate)
                if new_cost < best_cost:
                    results.append([new_cost, candidate])

        if len(results) > 1:
            better_found = True
            results.sort(key=lambda x: x[0])
        candidate_graph = results[0][1]

    return candidate_graph, network_cost(cost_function, candidate_graph)


def edge_turn_closest(input_graph, cost_function, n_neighbours):
    """Reduced Edge Turn (RET-ne): Edge Turn restricted to the closest reconnections.

    As :func:`edge_turn`, but when reconnecting a component only the ``n_neighbours``
    nodes of that component closest to the removed edge's other end are tried
    (Sect. 4.3 of the paper; ``n_neighbours`` is *ne*).
    """
    full_graph = complete_graph(input_graph)

    def closest(term, connected):
        sorted_dist = [
            (x[0], x[1]["weight"]) for x in dict(full_graph[term]).items() if x[0] in connected
        ]
        sorted_dist.sort(key=itemgetter(1))
        return [x[0] for x in sorted_dist][:n_neighbours]

    better_found = True
    candidate_graph = input_graph.copy()

    while better_found:
        better_found = False
        best_cost = network_cost(cost_function, candidate_graph)
        results = [[best_cost, candidate_graph.copy()]]

        for edge in candidate_graph.edges:
            for candidate in _edge_turn_candidates(candidate_graph, edge, closest):
                candidate = calculate_flows(candidate)
                new_cost = network_cost(cost_function, candidate)
                if new_cost < best_cost:
                    results.append([new_cost, candidate])

        if len(results) > 1:
            better_found = True
            results.sort(key=lambda x: x[0])
        candidate_graph = results[0][1]

    return candidate_graph, network_cost(cost_function, candidate_graph)


def edge_turn_recursive(input_graph, cost_function, recursion_level=2):
    """Nested Edge Turn (NET): Edge Turn with nested searches.

    As :func:`edge_turn`, but from every edge-turn candidate a nested edge-turn pass of
    depth ``recursion_level - 1`` is also run; improving nested results join the candidate
    list of the outer pass. The cheapest of all strictly improving candidates, direct or
    nested, becomes the incumbent. The published runs use ``recursion_level=2``.
    """
    better_found = True
    candidate_graph = input_graph.copy()

    while better_found:
        better_found = False
        best_cost = network_cost(cost_function, candidate_graph)
        results = [[best_cost, candidate_graph.copy()]]

        for edge in candidate_graph.edges:
            for candidate in _edge_turn_candidates(calculate_flows(candidate_graph), edge):
                candidate = calculate_flows(candidate)
                new_cost = network_cost(cost_function, candidate)
                if new_cost < best_cost:
                    results.append([new_cost, candidate])

                if recursion_level > 1:
                    nested, nested_cost = _edge_turn_nested(
                        candidate, cost_function, recursion_level - 1
                    )
                    if nested_cost < best_cost:
                        results.append([nested_cost, nested])

        if len(results) > 1:
            better_found = True
            results.sort(key=lambda x: x[0])
        candidate_graph = results[0][1]

    return candidate_graph, network_cost(cost_function, candidate_graph)


def _edge_turn_nested(input_graph, cost_function, recursion_level):
    """One steepest-descent edge-turn pass of :func:`edge_turn_recursive`.

    Returns the cheapest strictly improving candidate (direct or nested), else the input.
    """
    candidate_graph = input_graph.copy()
    best_cost = network_cost(cost_function, candidate_graph)
    results = [[best_cost, candidate_graph.copy()]]

    for edge in candidate_graph.edges:
        for candidate in _edge_turn_candidates(calculate_flows(candidate_graph), edge):
            candidate = calculate_flows(candidate)
            new_cost = network_cost(cost_function, candidate)
            if new_cost < best_cost:
                results.append([new_cost, candidate])

            if recursion_level > 1:
                nested, nested_cost = _edge_turn_nested(
                    candidate, cost_function, recursion_level - 1
                )
                if nested_cost < best_cost:
                    results.append([nested_cost, nested])

    if len(results) > 1:
        results.sort(key=lambda x: x[0])
    candidate_graph = results[0][1]

    return candidate_graph, network_cost(cost_function, candidate_graph)
