"""Network model: edge lengths, flows, cost and the minimum-spanning-tree starting solution.

A network is an undirected :class:`networkx.Graph` whose nodes carry

* ``pos``: a pair of planar coordinates ``(x, y)``;
* ``cap``: the supply of the node; positive for a source, negative for the sink,
  with all supplies summing to zero.

A candidate solution is a spanning tree of the nodes. Each tree edge carries

* ``edge_cap``: the flow on the edge, i.e. the absolute net supply of the subtree on one side;
* ``weight`` (optional): the Euclidean length of the edge, set when the edge was taken from
  the complete graph.

The cost of a tree is ``sum(edge_cap ** 0.6 * length)`` over its edges (Eqs. 2 and 3 of the paper).
Lengths are always recomputed from the node positions.
"""

import time

import networkx as nx
import numpy as np

#: Exponent of the capacity term in the edge cost.
COST_EXPONENT = 0.6


def cost_capacity(x):
    """Cost per unit length of an edge carrying the flow ``x``: ``x ** 0.6``.

    The concave exponent represents economies of scale: larger pipelines are relatively cheaper.
    """
    return x**0.6


def distance(a, b):
    """Euclidean distance between two points ``a = (x, y)`` and ``b = (x, y)``."""
    return np.sqrt((b[1] - a[1]) ** 2 + (b[0] - a[0]) ** 2)


def network_cost(cost_function, graph):
    """Total cost of a network: the sum over edges of ``cost_function(edge_cap) * length``.

    Edges are summed in the graph's edge iteration order.

    Args:
        cost_function: cost per unit length as a function of the edge flow,
            e.g. :func:`cost_capacity`.
        graph: network with node attribute ``pos`` and edge attribute ``edge_cap``.

    Returns:
        The cost as a ``numpy.float64``.
    """
    cost = 0
    for edge in graph.edges:
        pos_a = graph.nodes[edge[0]]["pos"]
        pos_b = graph.nodes[edge[1]]["pos"]

        capacity = graph.get_edge_data(*edge)["edge_cap"]

        length = distance(pos_a, pos_b)

        cost += (cost_function(capacity)) * length

    return cost


def calculate_flows(graph):
    """Return a copy of a tree with the flow ``edge_cap`` of every edge (leaf peeling).

    Leaves are removed repeatedly. The flow of the edge joining a leaf to its neighbour is
    the absolute value of the leaf's accumulated supply, which is then added to the
    neighbour. In a tree with balanced supplies this equals the net supply of the subtree
    cut off by the edge (Eqs. 4 and 5). Isolated nodes are ignored.

    The input graph is not modified. The input must be a forest; a graph containing a cycle
    is not supported.

    Method after Heijnen et al. (2020), https://doi.org/10.1002/sys.21492.
    """
    graph_out = graph.copy()
    graph_temp = graph.copy()
    graph_temp.remove_nodes_from(list(nx.isolates(graph_temp)))

    while len(graph_temp) > 1:
        to_remove = []
        for node in graph_temp:
            if graph_temp.degree(node) == 1:
                to_remove.append(node)
                for neighbour in graph_temp[node]:
                    graph_out[node][neighbour]["edge_cap"] = abs(graph_temp.nodes[node]["cap"])
                    graph_temp.nodes[neighbour]["cap"] = (
                        graph_temp.nodes[neighbour]["cap"] + graph_temp.nodes[node]["cap"]
                    )
                if len(graph_temp) == 2:
                    break
        graph_temp.remove_nodes_from(to_remove)
    return graph_out


def complete_graph(graph):
    """Complete graph on the nodes of ``graph``, with edge attribute ``weight`` = Euclidean length.

    Node order and attributes are those of ``graph``; the edges of ``graph`` are discarded.
    Each node's neighbours are listed in node order.
    """
    graph_full = graph.copy()
    graph_full.remove_edges_from(list(graph_full.edges))

    for node1 in graph_full.nodes:
        for node2 in graph_full.nodes:
            if node2 == node1:
                continue
            graph_full.add_edge(
                node1,
                node2,
                weight=distance(graph_full.nodes[node1]["pos"], graph_full.nodes[node2]["pos"]),
            )

    return graph_full


def build_network(nodes):
    """Graph of nodes without edges.

    Args:
        nodes: iterable of ``(label, (x, y), supply)``, in the intended node order.
    """
    graph = nx.Graph()
    for label, pos, cap in nodes:
        graph.add_node(label, pos=tuple(pos), cap=cap)
    return graph


def starting_tree(graph):
    """Euclidean minimum spanning tree of the nodes of ``graph``, with flows.

    This is the initial solution of every algorithm (Fig. 1 of the paper): the complete
    graph with Euclidean edge lengths, its minimum spanning tree (Kruskal), then the flows
    of :func:`calculate_flows`. The edges of ``graph`` are ignored.
    """
    return calculate_flows(nx.minimum_spanning_tree(complete_graph(graph)))


def run_timed(graph, cost_function, algorithm, *args):
    """Run ``algorithm(graph, cost_function, *args)`` and measure its wall-clock time.

    Returns:
        ``(solution, cost, seconds)``
    """
    start = time.time()
    solution, cost = algorithm(graph, cost_function, *args)
    end = time.time()
    return solution, cost, end - start
