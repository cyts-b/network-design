import random

import pytest

import network_design as nd
from network_design.instances import random_instances


def small_instances():
    """Small random networks (4 to 7 sources) drawn with fixed seeds."""
    out = []
    for n_sources, seed in [(4, 101), (5, 102), (6, 103), (7, 104)]:
        out.extend(random_instances(n_sources, 2, seed=seed))
    return out


def mixed_label_instance():
    """Sources with string labels and an integer sink, as in the German instances."""
    rng = random.Random(7)
    nodes = [
        (f"ID_{i}", (rng.random() * 1e5, rng.random() * 1e5), rng.random() * 1e6) for i in range(6)
    ]
    nodes.append((0, (rng.random() * 1e5, rng.random() * 1e5), -sum(c for *_, c in nodes)))
    return nd.build_network(nodes)


@pytest.fixture(scope="session")
def small_trees():
    return [nd.starting_tree(g) for g in small_instances()]


@pytest.fixture(scope="session")
def mixed_tree():
    return nd.starting_tree(mixed_label_instance())
