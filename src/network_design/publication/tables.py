"""Tables of the paper from the stored research results, written as CSV and Markdown.

Column names state the origin of every value: ``stored`` (research datasets), ``recomputed``
(derived anew from stored values or instances) and ``published`` (as printed in the paper,
for comparison only).
"""

import csv
from pathlib import Path

from . import summaries as S

#: Geographical regions of the clusters as named in Table 2 of the paper.
REGIONS = {
    1: "Berlin-Brandenburg",
    2: "Bremen",
    3: "Hamburg",
    4: "Southern Germany",
    5: "Central Germany",
}


def _write(output_dir, name, title, header, rows, notes=()):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / f"{name}.csv"
    with open(csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    md_path = output_dir / f"{name}.md"
    lines = [f"# {title}", "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(_fmt(v) for v in row) + " |" for row in rows]
    if notes:
        lines += ["", *(f"- {n}" for n in notes)]
    md_path.write_text("\n".join(lines) + "\n")
    return [csv_path, md_path]


def _fmt(v):
    if isinstance(v, float):
        return f"{v:.6g}"
    return "" if v is None else str(v)


def table_2(output_dir):
    """Emitters, distinct locations and nodes per source cluster (from the emitter table)."""
    rows = []
    for k, s in S.emitter_clusters().items():
        region = REGIONS.get(k, "large graph, Sect. 4.2 (not in Table 2)")
        rows.append(
            [
                k,
                region,
                s["emitters"],
                s["locations"],
                s["nodes"],
                round(s["emissions_t_per_yr"], 3),
            ]
        )
    header = [
        "cluster",
        "region (published)",
        "sources",
        "locations",
        "nodes_with_sink",
        "emissions_t_per_yr",
    ]
    return _write(output_dir, "table_2", "Table 2: CO2 source clusters", header, rows)


def table_3(output_dir):
    """Grid searches: omitted algorithms, sink locations, guaranteed optimum (stored data)."""
    rows = [
        [
            k,
            ", ".join(s["omitted"]) or "none",
            s["sink_locations"],
            "yes" if s["guaranteed_optimum"] else "no",
        ]
        for k, s in S.grid_search_overview().items()
    ]
    header = ["cluster", "algorithms_omitted", "sink_locations", "guaranteed_global_minimum"]
    return _write(
        output_dir, "table_3", "Table 3: grid searches around the source clusters", header, rows
    )


def table_4(output_dir):
    """Power-law fits t(n) = A n^B of the mean stored times (random sets with 5-28 sources)."""
    fits = S.power_law_fits()
    rows = []
    for a in [
        "local",
        "delta",
        "edge",
        "tabu",
        "vns",
        "delta2",
        "edge2",
        "shuffle_local",
        "shuffle_del",
        "shuffle_edge",
    ]:
        pa, pb = S.PUBLISHED_TABLE4[a]
        rows.append([S.label(a), fits[a]["A"] * 1e4, fits[a]["B"], pa, pb])
    header = ["algorithm", "A_1e-4_recomputed", "B_recomputed", "A_1e-4_published", "B_published"]
    notes = [
        "Fit: numpy.polyfit(log n, log mean t, 1, w=sqrt(mean t)), "
        "n = 5, 6, 7, 8, 9, 12, 18, 23, 28; mean t from the stored wall-clock times.",
        "Published values are truncated to two decimals.",
        "VSET A and NDC B differ from the published values; Table 5's published VSET prediction "
        "(30.66 h) corresponds to the recomputed VSET fit.",
    ]
    return _write(output_dir, "table_4", "Table 4: power-law fit parameters", header, rows, notes)


def table_5(output_dir):
    """Large graph (95 nodes): predicted and measured times, cost difference to VSET."""
    summary = S.large_graph_summary()
    rows = []
    for a in ["MST", "local", "edge", "delta", "tabu", "vns", "shuffle_edge"]:
        s = summary[a]
        pp, pm, pc = S.PUBLISHED_TABLE5[a]
        rows.append(
            [
                S.label(a),
                s["predicted_h"],
                s["measured_h"],
                s["cost_difference_percent"],
                pp,
                pm,
                pc,
            ]
        )
    header = [
        "algorithm",
        "predicted_h_recomputed",
        "measured_h_stored",
        "cost_difference_percent_stored",
        "predicted_h_published",
        "measured_h_published",
        "cost_difference_percent_published",
    ]
    notes = [
        "Predicted: recomputed Table 4 fit evaluated at n = 94 sources.",
        "Measured: stored wall-clock time of the published run.",
        "Cost difference: 100 (cost / cost_VSET - 1) with stored costs; the MST cost is "
        "recomputed (Euclidean minimum spanning tree of the stored instance), as the datasets "
        "do not store it.",
    ]
    return _write(
        output_dir, "table_5", "Table 5: large final CO2 source cluster", header, rows, notes
    )


def sink_location_range(output_dir):
    """Cost increase between the cheapest and dearest sink location per cluster (Appendix)."""
    rows = [[k, v] for k, v in S.sink_location_cost_range().items()]
    notes = [
        "100 (max / min - 1) of the reference cost over all sink locations "
        "(exhaustive optimum for cluster 1, optimal* for clusters 2-5), from stored costs.",
        "The Appendix text states 'up to almost 180%'.",
    ]
    return _write(
        output_dir,
        "sink_location_cost_range",
        "Sink-location cost range (Appendix)",
        ["cluster", "increase_percent"],
        rows,
        notes,
    )


def figure_13_metrics(output_dir):
    """Fig. 13 examples: cost change and distances d1 (Eq. 6), d2 (Eq. 7) from stored solutions."""
    published = {"a": "-5%", "b": "-0.4%"}
    rows = [
        [
            p,
            e["instance"],
            S.label(e["before"]),
            S.label(e["after"]),
            e["saving_percent"],
            e["d1"],
            e["d2"],
            published[p],
        ]
        for p, e in S.transformation_examples().items()
    ]
    header = [
        "panel",
        "sink_instance",
        "before",
        "after",
        "cost_change_percent_stored",
        "d1",
        "d2",
        "label_published",
    ]
    return _write(
        output_dir,
        "figure_13_metrics",
        "Fig. 13 example transformations (grid cluster 2)",
        header,
        rows,
    )


TABLES = {
    2: table_2,
    3: table_3,
    4: table_4,
    5: table_5,
}
EXTRAS = {
    "sink-range": sink_location_range,
    "fig13-metrics": figure_13_metrics,
}
