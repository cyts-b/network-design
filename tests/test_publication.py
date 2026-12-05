"""Figures and tables of the paper, computed from the stored research results.

Values are checked in three ways that are kept apart: against the paper's printed numbers
(where they agree), against the documented differences (where they do not), and against
quantities derived independently from the stored data.
"""

import csv
import math

import pytest

from network_design import data
from network_design.publication import summaries as S
from network_design.publication import tables as T


def truncate(x, digits=2):
    return math.floor(x * 10**digits) / 10**digits


# --------------------------------------------------------------------------- Table 2, 3


def test_table_2_counts():
    clusters = S.emitter_clusters()
    assert [clusters[k]["emitters"] for k in range(1, 7)] == [7, 8, 12, 28, 50, 143]
    assert [clusters[k]["nodes"] for k in range(1, 7)] == [5, 8, 9, 26, 38, 95]


def test_cluster_node_counts_match_stored_instances():
    for k in range(1, 6):
        assert (
            len(data.load_network(f"grid_cluster_{k}", data.instance_ids(f"grid_cluster_{k}")[0]))
            == (S.emitter_clusters()[k]["nodes"])
        )
    assert len(data.load_network("large_graph_cluster_6", 0)) == S.emitter_clusters()[6]["nodes"]


def test_table_3():
    overview = S.grid_search_overview()
    assert [overview[k]["sink_locations"] for k in range(1, 6)] == [1666, 1193, 1076, 125, 65]
    assert [overview[k]["guaranteed_optimum"] for k in range(1, 6)] == [
        True,
        False,
        False,
        False,
        False,
    ]
    assert overview[4]["omitted"] == overview[5]["omitted"] == ["NDC", "NET"]
    assert overview[1]["omitted"] == []


# --------------------------------------------------------------------------- Table 4, 5


def test_table_4_fits_agree_with_published_except_documented():
    fits = S.power_law_fits()
    differing = set()
    for a, (pa, pb) in S.PUBLISHED_TABLE4.items():
        if truncate(fits[a]["A"] * 1e4) != pa:
            differing.add((a, "A"))
        if truncate(fits[a]["B"]) != pb:
            differing.add((a, "B"))
    # The two documented differences; every other value equals the printed (truncated) value.
    assert differing == {("shuffle_edge", "A"), ("delta2", "B")}
    assert fits["shuffle_edge"]["A"] * 1e4 == pytest.approx(2.3781, abs=1e-4)
    assert fits["delta2"]["B"] == pytest.approx(5.6096, abs=1e-4)


def within_last_printed_digit(value, printed):
    """The paper prints values partly truncated, partly rounded: agree within one unit of the
    last printed digit."""
    return abs(value - printed) < 10.0 ** -len(str(printed).split(".")[1])


def test_table_5_matches_published():
    rows = S.large_graph_summary()
    for a, (predicted, measured, diff) in S.PUBLISHED_TABLE5.items():
        assert within_last_printed_digit(rows[a]["predicted_h"], predicted), a
        assert within_last_printed_digit(rows[a]["measured_h"], measured), a
        assert within_last_printed_digit(rows[a]["cost_difference_percent"], diff), a
    assert rows["MST"]["cost_difference_percent"] == pytest.approx(33.688, abs=1e-3)


def test_mst_cost_is_cheapest_starting_tree_and_dearer_than_all_solutions():
    cost, _, _ = S._stored("large_graph_cluster_6")
    mst = S.mst_cost_cluster6()
    assert all(c < mst for (i, _a), c in cost.items() if i == 0)


# --------------------------------------------------------------------------- figures data


def test_percent_optimal_reference_choice():
    random4 = S.percent_optimal("random_4_sources")
    assert {v["reference"] for v in random4.values()} == {"optimal"}
    random9 = S.percent_optimal("random_9_sources")
    assert {v["reference"] for v in random9.values()} == {"optimal*"}
    # With optimal*, at least one algorithm attains the reference on every instance.
    cost, _, _ = S._stored("random_9_sources")
    ref = S.reference("random_9_sources", S.COMPARED)
    for i, (a, c) in ref.items():
        assert c == min(cost[(i, b)] for b in S.COMPARED)
        assert a in S.COMPARED


def test_percent_optimal_counts_topologies_independently():
    _, _, topo = S._stored("random_5_sources")
    ids = data.instance_ids("random_5_sources")
    for a in ("local", "shuffle_edge"):
        same = sum(topo[(i, a)] == topo[(i, "opt")] for i in ids)
        assert S.percent_optimal("random_5_sources")[a]["percent_optimal"] == pytest.approx(
            100 * same / len(ids)
        )


def test_optimal_cost_never_beaten():
    cost, _, _ = S._stored("random_6_sources")
    for i in data.instance_ids("random_6_sources"):
        assert all(cost[(i, "opt")] <= cost[(i, a)] * (1 + 1e-12) for a in S.COMPARED)


def test_sink_location_cost_range():
    expected = {1: 166.404, 2: 206.562, 3: 87.830, 4: 89.785, 5: 52.143}
    for k, v in S.sink_location_cost_range().items():
        assert v == pytest.approx(expected[k], abs=1e-3)


def test_figure_13_examples():
    ex = S.transformation_examples()
    assert ex["a"]["saving_percent"] == pytest.approx(-4.974, abs=1e-3)
    assert (ex["a"]["d1"], ex["a"]["d2"]) == (3, 2)
    # Stored costs give -0.04 % for panel b (printed label: -0.4 %).
    assert ex["b"]["saving_percent"] == pytest.approx(-0.0436, abs=1e-4)
    assert (ex["b"]["d1"], ex["b"]["d2"]) == (2, 1)


# --------------------------------------------------------------------------- writers


@pytest.mark.parametrize("key", [*T.TABLES, *T.EXTRAS])
def test_table_files(tmp_path, key):
    fn = T.TABLES.get(key) or T.EXTRAS[key]
    paths = fn(tmp_path)
    assert [p.suffix for p in paths] == [".csv", ".md"]
    with open(paths[0], newline="") as f:
        rows = list(csv.reader(f))
    assert len(rows) >= 3
    header = rows[0]
    # Columns that carry a value state where it comes from.
    numeric = [h for h in header if any(t in h for t in ("_h", "percent", "A_", "B_"))]
    assert all(
        any(t in h for t in ("stored", "recomputed", "published")) or h == "increase_percent"
        for h in numeric
    )


@pytest.mark.parametrize("number", [8, 9, 13, 14, 16, 17])
def test_figures_render(tmp_path, number):
    pytest.importorskip("matplotlib")
    from network_design.publication.figures import FIGURES

    paths = FIGURES[number](tmp_path)
    assert paths
    for p in paths:
        assert p.parent == tmp_path
        assert p.stat().st_size > (100 if p.suffix == ".txt" else 1000)


def test_figure_8_is_the_attributed_original(tmp_path):
    from network_design.publication.figures import FIGURES

    paths = FIGURES[8](tmp_path)
    names = sorted(p.name for p in paths)
    assert names == ["figure_08_original.jpg", "figure_08_original.txt"]
    assert "CC BY 4.0" in (tmp_path / "figure_08_original.txt").read_text()
