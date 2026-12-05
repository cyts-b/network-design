"""Compare Edge Turn and VSET with the exhaustive optimum on freshly generated random networks.

    uv run python examples/random_instances.py

New random instances, generated with the paper's generator but a different seed; the results
are new runs, not stored results of the paper.
"""

import network_design as nd
from network_design.instances import random_instances

N_SOURCES, N_INSTANCES, SEED = 5, 20, 12345

hits = {"edge": 0, "shuffle_edge": 0}
for network in random_instances(N_SOURCES, N_INSTANCES, seed=SEED):
    tree = nd.starting_tree(network)
    optimum, _ = nd.optimal_from_prufer_sequence(network, nd.cost_capacity)
    best = {frozenset(e) for e in optimum.edges}
    for key in hits:
        solution, _ = nd.get_algorithm(key).function(tree, nd.cost_capacity)
        hits[key] += {frozenset(e) for e in solution.edges} == best

for key, n in hits.items():
    print(f"{nd.get_algorithm(key).abbreviation:5s} optimal on {n}/{N_INSTANCES} instances")
