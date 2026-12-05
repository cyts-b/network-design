"""Exact minimum-cost tree by enumeration of all labelled trees (Prüfer sequences)."""

from itertools import product

import networkx as nx
import numpy as np

from .network import calculate_flows, network_cost


def optimal_from_prufer_sequence(input_graph, cost_function):
    """Guaranteed minimum-cost spanning tree, by enumerating every labelled tree.

    Every Prüfer sequence of length ``n - 2`` over the ``n`` nodes (in lexicographic order of
    :func:`itertools.product`) is decoded to a tree, its flows and cost are computed, and the
    first tree of strictly lowest cost is kept. There are ``n ** (n - 2)`` trees, so this is
    practical only for small networks (the paper uses it up to 9 nodes, i.e. 8 sources).

    The edges of ``input_graph`` are ignored; only its nodes and their attributes are used.
    Requires at least 2 nodes.
    """
    graph = input_graph.copy()
    nodes_num = len(list(graph))
    if nodes_num < 2:
        raise ValueError("Prüfer enumeration needs at least 2 nodes")

    # Work with integer labels 0..n-1 (node order), relabel each candidate afterwards
    labels = dict(zip(range(nodes_num), graph.nodes(), strict=True))
    graph = nx.convert_node_labels_to_integers(graph)

    best_cost = np.inf
    for sequence in product(range(nodes_num), repeat=nodes_num - 2):
        candidate = graph.copy()
        candidate.remove_edges_from(list(candidate.edges()))
        candidate.add_edges_from(list(nx.from_prufer_sequence(sequence).edges()))

        candidate = nx.relabel_nodes(candidate, labels)
        candidate = calculate_flows(candidate)

        new_cost = network_cost(cost_function, candidate)
        if new_cost < best_cost:
            incumbent = candidate.copy()
            best_cost = new_cost

    return incumbent, best_cost
