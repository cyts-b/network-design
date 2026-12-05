"""Design a network for your own sources and sink.

    uv run python examples/custom_network.py

Supplies are positive for sources and negative for the sink and must sum to zero. Lengths are
Euclidean in the units of the coordinates; the edge cost is flow ** 0.6 * length.
"""

import network_design as nd

sources = [
    ("A", (0.0, 0.0), 120.0),
    ("B", (4.0, 1.0), 30.0),
    ("C", (5.0, 4.0), 60.0),
    ("D", (1.0, 5.0), 10.0),
    ("E", (7.0, 2.0), 80.0),
]
sink = ("sink", (3.0, 3.0), -sum(s[2] for s in sources))

network = nd.build_network([*sources, sink])
tree = nd.starting_tree(network)
print(f"MST cost:        {nd.network_cost(nd.cost_capacity, tree):.3f}")

solution, cost = nd.high_valency_shuffle_edge_turn(tree, nd.cost_capacity)
print(f"VSET cost:       {cost:.3f}")
for u, v, flow in solution.edges(data="edge_cap"):
    print(f"  {u:>4} -- {v:<4} flow {flow:g}")

optimum, optimal_cost = nd.optimal_from_prufer_sequence(network, nd.cost_capacity)
print(f"optimum (6^4 = 1296 trees enumerated): {optimal_cost:.3f}")
same = {frozenset(e) for e in solution.edges} == {frozenset(e) for e in optimum.edges}
print(f"VSET found the optimal topology: {same}")
