"""Access to the research datasets of the paper, shipped with the package.

Every result dataset (``random_7_sources``, ``grid_cluster_2``, …) has five tables:

``instances``
    one row per instance (``instance`` id; for the German instances the sink location);
``nodes``
    the nodes of every instance in their original order (``node_order``), with label,
    coordinates ``x``, ``y`` and supply ``cap``;
``node_overrides``
    solution-specific node values that differ from ``nodes`` (two rows in total);
``solutions``
    the stored objective ``cost`` and wall-clock time ``time_s`` of every
    (instance, algorithm) of the published runs;
``edges``
    the edges of every stored solution in their original order and orientation, with the
    stored flow ``edge_cap`` and length ``weight`` (null where the edge had no length
    attribute).

Algorithm keys are those of :data:`network_design.ALGORITHMS`. See ``docs/data.md`` for the
complete schema, units and provenance.
"""

import json
from functools import cache
from importlib.resources import files
from pathlib import Path

import networkx as nx
import numpy as np
import pyarrow.compute as pc
import pyarrow.parquet as pq

#: Directory holding the datasets.
DATA_DIR = Path(str(files("network_design") / "data"))

_TABLES = ("instances", "nodes", "node_overrides", "solutions", "edges")


def data_path(*parts):
    """Path of a file or directory inside the shipped data directory."""
    path = DATA_DIR.joinpath(*parts)
    if not path.exists():
        raise FileNotFoundError(f"no such data file: {path}")
    return path


def list_datasets():
    """Names of the result datasets (those with a ``solutions`` table)."""
    return sorted(p.parent.name for p in DATA_DIR.glob("*/solutions.parquet"))


@cache
def metadata(dataset):
    """Metadata of a dataset: description, experiment parameters, provenance, table checksums."""
    return json.loads(data_path(dataset, "metadata.json").read_text())


@cache
def read_table(dataset, table):
    """One table of a dataset as a :class:`pyarrow.Table` (``.to_pandas()`` converts it)."""
    if table not in _TABLES:
        raise ValueError(f"table must be one of {_TABLES}")
    return pq.read_table(data_path(dataset, f"{table}.parquet"))


def load_solutions(dataset):
    """Stored costs and times of every (instance, algorithm), as a :class:`pyarrow.Table`."""
    return read_table(dataset, "solutions")


def load_emitters():
    """The emitter table (German EU-ETS installations, EPSG:3857), as a :class:`pyarrow.Table`."""
    return pq.read_table(data_path("emitters", "table.parquet"))


def _sink_supply_is_numpy(dataset):
    # The random generators computed the sink supply with numpy (-np.sum); keep its type.
    meta = metadata(dataset)
    ref = meta["reference_graph_column_for_nodes"].removeprefix("graphs_")
    return "numpy.float64" in meta["observed_value_types"][f"node.cap|{ref}"]


@cache
def _nodes_by_instance(dataset):
    table = read_table(dataset, "nodes").sort_by(
        [("instance", "ascending"), ("node_order", "ascending")]
    )
    columns = table.to_pydict()
    numpy_sink = _sink_supply_is_numpy(dataset)
    out = {}
    for i, order, label, label_type, x, y, cap in zip(
        columns["instance"],
        columns["node_order"],
        columns["node_label"],
        columns["node_label_type"],
        columns["x"],
        columns["y"],
        columns["cap"],
        strict=True,
    ):
        nodes = out.setdefault(i, [])
        if order != len(nodes):
            raise ValueError(f"{dataset} instance {i}: node_order is not contiguous")
        label = int(label) if label_type == "int" else label
        if numpy_sink and cap < 0:
            cap = np.float64(cap)
        nodes.append((label, (x, y), cap))
    return out


def instance_ids(dataset):
    """Instance ids of a dataset."""
    return sorted(_nodes_by_instance(dataset))


def load_nodes(dataset, instance):
    """Nodes of one instance as ``[(label, (x, y), supply), ...]`` in their original order.

    Labels keep their original type: random instances use integers (sources ``1..n``, sink
    ``0`` last); the German instances use emitter-ID strings and the integer sink ``0``.
    """
    try:
        return list(_nodes_by_instance(dataset)[instance])
    except KeyError:
        raise KeyError(f"{dataset} has no instance {instance}") from None


def load_network(dataset, instance):
    """Nodes of one instance as a graph without edges (input of :func:`starting_tree`)."""
    graph = nx.Graph()
    for label, pos, cap in load_nodes(dataset, instance):
        graph.add_node(label, pos=pos, cap=cap)
    return graph


def load_stored_solution(dataset, instance, algorithm):
    """The stored solution of one (instance, algorithm) of the published runs, as a graph.

    Nodes are in their original order (with any solution-specific override applied); edges
    are added in their stored order and orientation, with the stored ``edge_cap`` and, where
    present, ``weight``.
    """
    nodes = load_nodes(dataset, instance)
    overrides = read_table(dataset, "node_overrides")
    mask = pc.and_(
        pc.equal(overrides["instance"], instance), pc.equal(overrides["algorithm"], algorithm)
    )
    for row in overrides.filter(mask).to_pylist():
        label, _, _ = nodes[row["node_order"]]
        nodes[row["node_order"]] = (label, (row["x"], row["y"]), row["cap"])

    edges = read_table(dataset, "edges")
    mask = pc.and_(pc.equal(edges["instance"], instance), pc.equal(edges["algorithm"], algorithm))
    rows = edges.filter(mask).sort_by("edge_order").to_pylist()
    if not rows:
        raise KeyError(f"{dataset} has no stored solution for instance {instance}, {algorithm!r}")

    graph = nx.Graph()
    for label, pos, cap in nodes:
        graph.add_node(label, pos=pos, cap=cap)
    for row in rows:
        attrs = {"edge_cap": row["edge_cap"]}
        if row["weight"] is not None:
            attrs["weight"] = row["weight"]
        graph.add_edge(nodes[row["u"]][0], nodes[row["v"]][0], **attrs)
    return graph


def stored_cost(dataset, instance, algorithm):
    """Stored objective value of one (instance, algorithm) of the published runs."""
    table = load_solutions(dataset)
    mask = pc.and_(pc.equal(table["instance"], instance), pc.equal(table["algorithm"], algorithm))
    rows = table.filter(mask).to_pylist()
    if not rows:
        raise KeyError(f"{dataset} has no stored solution for instance {instance}, {algorithm!r}")
    return rows[0]["cost"]


def stored_topologies(dataset):
    """Undirected edge sets of all stored solutions: ``{(instance, algorithm): frozenset}``.

    Edges are given as ``frozenset({u, v})`` of ``node_order`` indices.
    """
    columns = read_table(dataset, "edges").select(["instance", "algorithm", "u", "v"]).to_pydict()
    out = {}
    for i, a, u, v in zip(
        columns["instance"], columns["algorithm"], columns["u"], columns["v"], strict=True
    ):
        out.setdefault((i, a), set()).add(frozenset((u, v)))
    return {k: frozenset(v) for k, v in out.items()}


def load_border():
    """Outline of Germany as a list of rings ``[(lon, lat), ...]`` in WGS84 (EPSG:4326).

    Read from the shapefile shipped in ``data/german_borders/shapefile``.
    """
    from .shapefile import read_polygon_rings

    return read_polygon_rings(data_path("german_borders", "shapefile", "german_borders.shp"))
