"""Independent verification of candidate networks.

These checks use neither networkx nor the package's own flow and cost routines:
a union-find tree test, flows as subtree supply sums rooted at the sink (``math.fsum``),
and the objective from ``math.hypot`` lengths summed with ``math.fsum``.
"""

import math

EXPONENT = 0.6
COST_RTOL = 1e-12


def nodes_of(graph):
    """``[(label, x, y, supply)]`` in node order."""
    return [(n, d["pos"][0], d["pos"][1], d["cap"]) for n, d in graph.nodes(data=True)]


def edge_set(graph):
    """Undirected edge set of a graph as frozensets of labels."""
    return frozenset(frozenset(e) for e in graph.edges())


def is_spanning_tree(labels, edges):
    """True if ``edges`` form a spanning tree on ``labels`` (union-find)."""
    labels = list(labels)
    if len(edges) != len(labels) - 1:
        return False
    parent = {n: n for n in labels}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for u, v in edges:
        if u not in parent or v not in parent:
            return False
        ru, rv = find(u), find(v)
        if ru == rv:
            return False
        parent[ru] = rv
    return True


def subtree_flows(supplies, edges):
    """Flow of every tree edge: absolute net supply of the subtree away from the sink."""
    sink = min(supplies, key=lambda n: supplies[n])
    adjacency = {n: [] for n in supplies}
    for u, v in edges:
        adjacency[u].append(v)
        adjacency[v].append(u)
    order, parent = [sink], {sink: None}
    for node in order:
        for nbr in adjacency[node]:
            if nbr not in parent:
                parent[nbr] = node
                order.append(nbr)
    members = {n: [n] for n in order}
    for node in reversed(order[1:]):
        members[parent[node]].extend(members[node])
    return {
        frozenset((n, parent[n])): abs(math.fsum(supplies[m] for m in members[n]))
        for n in order[1:]
    }


def flow_bound(supplies):
    """Rounding bound for leaf-peeling flows: ``n * 2**-53 * sum(|supply|)``."""
    return len(supplies) * 2.0**-53 * math.fsum(abs(c) for c in supplies.values())


def independent_cost(positions, flows):
    """Objective ``sum(flow ** 0.6 * length)`` from independent flows and ``math.hypot``."""
    terms = []
    for edge, q in flows.items():
        u, v = tuple(edge)
        (x1, y1), (x2, y2) = positions[u], positions[v]
        terms.append(q**EXPONENT * math.hypot(x2 - x1, y2 - y1))
    return math.fsum(terms)


def assert_valid_solution(solution, cost, reference_nodes):
    """Assert that ``solution`` is a valid network for ``reference_nodes`` with objective ``cost``.

    Checks: node set, order and attributes unchanged; spanning tree; every edge flow within the
    rounding bound of the subtree supply sum; ``cost`` within ``COST_RTOL`` of the independently
    computed objective.
    """
    assert nodes_of(solution) == reference_nodes, "node set or node attributes changed"
    labels = [n for n, *_ in reference_nodes]
    edges = list(solution.edges())
    assert is_spanning_tree(labels, edges), "not a spanning tree"

    supplies = {n: c for n, _, _, c in reference_nodes}
    positions = {n: (x, y) for n, x, y, _ in reference_nodes}
    flows = subtree_flows(supplies, edges)
    bound = flow_bound(supplies)
    for u, v in edges:
        assert abs(solution[u][v]["edge_cap"] - flows[frozenset((u, v))]) <= bound, (
            f"flow on {(u, v)} violates conservation"
        )
    expected = independent_cost(positions, flows)
    assert math.isclose(cost, expected, rel_tol=COST_RTOL, abs_tol=0.0), (cost, expected)
    return flows
