"""Generators of the problem instances of the paper.

Random instances (Sect. 3.1)
    Sources and sink uniformly distributed on the unit square; source supplies ``(100 U)^3``
    with ``U`` uniform on [0, 1); the sink takes the negated sum (Eq. 1).

German instances (Sects. 3.2 and 4.2)
    Sources are the emitters of one spatial cluster, with co-located emitters merged into
    one node. The sink is either a point of a regular grid around the cluster (grid search)
    or the emission-weighted centroid of the sources (large graph, cluster 6). Coordinates
    are EPSG:3857 (Web Mercator) metres; supplies are mean annual emissions in t CO2/yr.

The instances used in the paper are stored in the research datasets
(:func:`network_design.data.load_network`); the stored values are authoritative. Regenerated
random supplies can differ from the stored ones in the last bit on some platforms, because
the platform's ``pow`` is not always correctly rounded.
"""

import random

import networkx as nx
import numpy as np

#: Buffer around the convex hull of a cluster within which sinks are placed (EPSG:3857 metres).
SINK_GRID_BUFFER = 50000
#: Grid points along x (``n_pointsx``) of the published grid searches, by cluster.
SINK_GRID_POINTS_X = {1: 60, 2: 40, 3: 40, 4: 15, 5: 10}
#: Published random-instance sets: number of sources -> number of instances.
RANDOM_SETS = {4: 10000, 5: 2000, 6: 1000, 7: 100, 8: 100, 9: 200, 12: 50, 18: 50, 23: 20, 28: 10}


def random_instance(n_sources, rng=random):
    """One random network: ``n_sources`` sources labelled ``1..n`` and the sink ``0`` (last).

    Random numbers are drawn from ``rng`` in this order: source positions, source supplies,
    sink position.
    """
    pos_sources = [(rng.random(), rng.random()) for _ in range(n_sources)]
    cap_sources = [(rng.random() * 100.0) ** 3 for _ in range(n_sources)]
    cap_sink = -np.sum(cap_sources)

    sink_pos = (rng.random(), rng.random())

    graph = nx.Graph()
    for i in range(n_sources):
        graph.add_node(i + 1, pos=pos_sources[i], cap=cap_sources[i])
    graph.add_node(0, pos=sink_pos, cap=cap_sink)
    return graph


def random_instances(n_sources, n_instances, seed=None):
    """A list of random networks as generated for the paper.

    The published sets seed Python's random generator with the number of sources
    (``seed=None``) and draw the instances one after the other.
    """
    rng = random.Random(n_sources if seed is None else seed)
    return [random_instance(n_sources, rng) for _ in range(n_instances)]


def _emitter_rows(cluster):
    from .data import load_emitters

    table = load_emitters().select(
        ["index_label", "spatial_cluster_euc", "em_mean", "geometry_x", "geometry_y", "x", "y"]
    )
    rows = [r for r in table.to_pylist() if r["spatial_cluster_euc"] == cluster]
    if not rows:
        raise ValueError(f"no emitters in cluster {cluster}")
    return rows


def merge_colocated_sources(rows, value="em_mean"):
    """Merge emitters with identical coordinates into one source with summed emissions.

    Repeatedly, the first emitter (in table order) that shares its location with others is
    merged with them: the merged record is that of the largest emitter, labelled
    ``"<label> combined"``, with the summed ``value``; it is appended at the end and the
    merged records are removed.

    Args:
        rows: list of dicts with keys ``index_label``, ``geometry_x``, ``geometry_y`` and
            ``value``, in table order.
    """
    rows = list(rows)
    while True:
        repeat = False
        for row_i in rows:
            location = (row_i["geometry_x"], row_i["geometry_y"])
            group = [row_i] + [
                r for r in rows if r is not row_i and (r["geometry_x"], r["geometry_y"]) == location
            ]
            if len(group) > 1:
                values = np.array([r[value] for r in group], dtype="float64")
                biggest = group[int(values.argmax())]
                merged = dict(biggest)
                merged["index_label"] = biggest["index_label"] + " combined"
                merged[value] = float(np.sum(values))
                labels = {r["index_label"] for r in group}
                rows = [r for r in rows if r["index_label"] not in labels] + [merged]
                repeat = True
                break
        if not repeat:
            break
    return rows


def cluster_sources(cluster):
    """Merged sources of one emitter cluster: ``[(label, (x, y), em_mean), ...]``."""
    rows = merge_colocated_sources(_emitter_rows(cluster))
    return [(r["index_label"], (r["geometry_x"], r["geometry_y"]), r["em_mean"]) for r in rows]


def sink_grid(cluster, n_points_x=None):
    """Candidate sink locations of the grid search around one cluster (requires shapely).

    A regular grid with spacing ``(maxx - minx) / n_points_x`` covers the bounding box of the
    convex hull of the merged sources buffered by 50,000 EPSG:3857 units (the paper's "50 km");
    the grid points inside the buffered hull are the sink locations.

    Returns:
        list of ``(x, y)`` in EPSG:3857.
    """
    try:
        from shapely.geometry import MultiPoint, Point
    except ImportError as exc:
        raise ImportError(
            "sink_grid needs shapely: install the 'spatial' extra, "
            "e.g. pip install 'network-design[spatial]'"
        ) from exc

    n_points_x = SINK_GRID_POINTS_X[cluster] if n_points_x is None else n_points_x
    sources = merge_colocated_sources(_emitter_rows(cluster))
    hull = MultiPoint([Point(r["geometry_x"], r["geometry_y"]) for r in sources]).convex_hull
    region = hull.buffer(SINK_GRID_BUFFER)
    minx, miny, maxx, maxy = region.bounds

    dx = (maxx - minx) / n_points_x
    n_points_y = int((maxy - miny) / dx)
    points = [
        Point(minx + x * dx, miny + y * dx)
        for x in range(n_points_x + 1)
        for y in range(n_points_y + 1)
    ]
    inside = region.intersection(MultiPoint(points))
    return [(p.x, p.y) for p in getattr(inside, "geoms", [inside])]


def cluster_network(cluster, sink):
    """Network of one emitter cluster with the sink (label ``0``) at ``sink = (x, y)``."""
    sources = cluster_sources(cluster)
    graph = nx.Graph()
    for label, pos, cap in sources:
        graph.add_node(label, pos=pos, cap=cap)
    graph.add_node(0, pos=tuple(sink), cap=float(-np.sum(np.array([c for _, _, c in sources]))))
    return graph


def weighted_centroid(cluster):
    """Emission-weighted centroid of the emitters of a cluster (sink of Sect. 4.2).

    Computed over the individual emitters (before co-located ones are merged), which in exact
    arithmetic equals the centroid of the merged sources; this summation reproduces the stored
    cluster-6 sink position bitwise.
    """
    rows = _emitter_rows(cluster)
    em = np.array([r["em_mean"] for r in rows])
    x = np.array([r["x"] for r in rows])
    y = np.array([r["y"] for r in rows])
    return (float(np.sum(x * em) / em.sum()), float(np.sum(y * em) / em.sum()))
