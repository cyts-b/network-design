"""Run three algorithms on one stored instance of the paper and compare with the stored results.

uv run python examples/quickstart.py
"""

import network_design as nd
from network_design import data

DATASET, INSTANCE = "random_7_sources", 3

network = nd.load_network(DATASET, INSTANCE)  # 7 sources + sink, no edges
tree = nd.starting_tree(network)  # Euclidean minimum spanning tree with flows
mst_cost = nd.network_cost(nd.cost_capacity, tree)
print(f"{DATASET} #{INSTANCE}: {len(network)} nodes, MST cost {mst_cost:.4f}")

for key in ("local", "edge", "shuffle_edge"):
    algorithm = nd.get_algorithm(key)
    solution, cost = algorithm.function(tree, nd.cost_capacity)
    stored = data.stored_cost(DATASET, INSTANCE, key)
    print(f"  {algorithm.abbreviation:5s} cost {cost:.4f}   stored {stored:.4f}")

print(f"  exhaustive optimum (stored) {data.stored_cost(DATASET, INSTANCE, 'opt'):.4f}")
