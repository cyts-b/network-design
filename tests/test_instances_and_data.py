"""Instance generators against the stored instances, and integrity of the shipped datasets."""

import hashlib
import math

import numpy as np
import pytest
from checks import assert_valid_solution, is_spanning_tree, nodes_of

import network_design as nd
from network_design import data, instances

PUBLICATION_DATASETS = [
    *(f"random_{n}_sources" for n in (4, 5, 6, 7, 8, 9, 12, 18, 23, 28)),
    "reduced_edge_turn_28_sources",
    *(f"grid_cluster_{k}" for k in range(1, 6)),
    "large_graph_cluster_6",
]


def test_shipped_files_match_checksums():
    lines = (data.DATA_DIR / "SHA256SUMS").read_text().splitlines()
    assert len(lines) >= 100
    for line in lines:
        digest, rel = line.split(None, 1)
        assert hashlib.sha256((data.DATA_DIR / rel).read_bytes()).hexdigest() == digest, rel


def test_every_shipped_file_is_listed():
    listed = {
        line.split(None, 1)[1] for line in (data.DATA_DIR / "SHA256SUMS").read_text().splitlines()
    }
    shipped = {
        p.relative_to(data.DATA_DIR).as_posix()
        for p in data.DATA_DIR.rglob("*")
        if p.is_file() and p.name != "SHA256SUMS" and "__pycache__" not in p.parts
    }
    assert shipped == listed


def test_table_checksums_in_metadata():
    for ds in PUBLICATION_DATASETS:
        for table, info in data.metadata(ds)["tables"].items():
            path = data.data_path(ds, f"{table}.parquet")
            assert hashlib.sha256(path.read_bytes()).hexdigest() == info["sha256"], (ds, table)


def test_dataset_list():
    assert data.list_datasets() == sorted(PUBLICATION_DATASETS)


@pytest.mark.parametrize("dataset", PUBLICATION_DATASETS)
def test_stored_solutions_of_first_instance(dataset):
    """Every stored solution of the first instance is a valid tree with consistent flows, and
    its stored cost equals the independently recomputed objective."""
    instance = data.instance_ids(dataset)[0]
    algorithms = sorted(set(data.metadata(dataset)["algorithms_in_column_order"]))
    for algorithm in algorithms:
        solution = data.load_stored_solution(dataset, instance, algorithm)
        stored = data.stored_cost(dataset, instance, algorithm)
        assert_valid_solution(solution, stored, nodes_of(solution))
        assert math.isclose(nd.network_cost(nd.cost_capacity, solution), stored, rel_tol=1e-12)


def test_label_types():
    random_nodes = data.load_nodes("random_7_sources", 0)
    assert [n for n, *_ in random_nodes] == [1, 2, 3, 4, 5, 6, 7, 0]
    assert isinstance(random_nodes[-1][2], np.float64)
    grid_nodes = data.load_nodes("grid_cluster_2", 0)
    assert all(isinstance(n, str) for n, *_ in grid_nodes[:-1]) and grid_nodes[-1][0] == 0
    assert all(type(c) is float for *_, c in grid_nodes)


def test_unknown_instance():
    with pytest.raises(KeyError):
        data.load_nodes("random_7_sources", 100)


def test_emitters_and_border():
    emitters = data.load_emitters()
    assert emitters.num_rows == 299
    rings = data.load_border()
    assert len(rings) > 1
    lon = [p[0] for ring in rings for p in ring]
    lat = [p[1] for ring in rings for p in ring]
    assert 5 < min(lon) < 6.5 and 14.5 < max(lon) < 15.5
    assert 47 < min(lat) < 48 and 54.5 < max(lat) < 55.5


@pytest.mark.parametrize(("n_sources", "n_instances"), [(7, 100), (8, 100), (12, 50)])
def test_random_generator_reproduces_stored_instances(n_sources, n_instances):
    """Positions are reproduced bitwise. Supplies agree to within one unit in the last place,
    and the sink supply equals the negated numpy sum of the stored source supplies; platform
    ``pow`` implementations differ in the last bit for a few supplies."""
    generated = instances.random_instances(n_sources, n_instances)
    for i, graph in enumerate(generated):
        stored = data.load_nodes(f"random_{n_sources}_sources", i)
        assert [(n, p) for n, p, _ in nodes(graph)] == [(n, p) for n, p, _ in stored]
        for (_, _, c_gen), (_, _, c_st) in zip(nodes(graph), stored[:-1], strict=False):
            assert abs(c_gen - c_st) <= np.spacing(c_st)
        assert stored[-1][2] == -np.sum([c for *_, c in stored[:-1]])


def nodes(graph):
    return [(n, d["pos"], d["cap"]) for n, d in graph.nodes(data=True)]


@pytest.mark.parametrize("cluster", range(1, 7))
def test_spatial_sources_reproduce_stored_instances(cluster):
    dataset = f"grid_cluster_{cluster}" if cluster < 6 else "large_graph_cluster_6"
    stored = data.load_nodes(dataset, data.instance_ids(dataset)[0])
    generated = nodes(instances.cluster_network(cluster, stored[-1][1]))
    assert generated == stored
    assert [type(c) for *_, c in generated] == [type(c) for *_, c in stored]


def test_weighted_centroid_is_the_stored_sink():
    sink = data.load_nodes("large_graph_cluster_6", 0)[-1]
    assert instances.weighted_centroid(6) == sink[1]
    assert len(data.load_nodes("large_graph_cluster_6", 0)) == 95


@pytest.mark.parametrize("cluster", range(1, 6))
def test_sink_grid_reproduces_stored_sink_locations(cluster):
    pytest.importorskip("shapely")
    table = data.read_table(f"grid_cluster_{cluster}", "instances").to_pydict()
    stored = list(zip(table["geometry_x"], table["geometry_y"], strict=True))
    assert instances.sink_grid(cluster) == stored
    assert len(stored) == {1: 1666, 2: 1193, 3: 1076, 4: 125, 5: 65}[cluster]


def test_generated_instance_gives_valid_starting_tree():
    graph = instances.random_instance(9)
    tree = nd.starting_tree(graph)
    assert is_spanning_tree(list(tree.nodes), list(tree.edges))
    assert [n for n in tree.nodes] == [*range(1, 10), 0]
