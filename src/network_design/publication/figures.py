"""Figures of the paper, drawn from the stored research results (requires matplotlib).

Every function writes its figure(s) to ``output_dir`` and returns the written paths.
Values are those of :mod:`network_design.publication.summaries`; nothing is re-optimised.
Rendering follows the paper's content (quantities, data selections, labels) but not its exact
styling.
"""

import math
import shutil
from importlib.resources import files
from pathlib import Path

import numpy as np

from .. import data
from . import summaries as S

#: Algorithm markers (monochrome; a ring marks the High Valency Shuffle variants).
MARKERS = {
    "local": {"marker": "s", "hollow": True},
    "delta": {"marker": "o", "hollow": False, "size": 12},
    "edge": {"marker": "x", "hollow": False},
    "tabu": {"marker": ">", "hollow": True},
    "vns": {"marker": "<", "hollow": True},
    "delta2": {"marker": "h", "hollow": True},
    "edge2": {"marker": "*", "hollow": False},
    "shuffle_local": {"marker": "s", "hollow": True, "ring": True},
    "shuffle_del": {"marker": "o", "hollow": False, "size": 12, "ring": True},
    "shuffle_edge": {"marker": "x", "hollow": False, "ring": True},
}
NAMES = {
    "local": "Local Search (LS)",
    "delta": "Delta Change (DC)",
    "edge": "Edge Turn (ET)",
    "tabu": "Tabu",
    "vns": "VNS",
    "delta2": "Nested Delta Change (NDC)",
    "edge2": "Nested Edge Turn (NET)",
    "shuffle_local": "Valency Shuffle Local Search (VSLS)",
    "shuffle_del": "Valency Shuffle Delta Change (VSDC)",
    "shuffle_edge": "Valency Shuffle Edge Turn (VSET)",
}
#: Categorical colours of the source clusters 1-5 (identity; always with a legend).
CLUSTER_COLOURS = {1: "#257de0", 2: "#f47230", 3: "#00b894", 4: "#f2a600", 5: "#ee7fac"}
OTHER_EMITTERS = "#9a9a9a"
INK, MUTED = "#222222", "#666666"
BORDER_FACE, BORDER_EDGE = "#ece6ee", "#8a8a8a"
#: Map frames (EPSG:3857 metres) of the grid-search maps, by cluster.
FRAMES = {
    1: ((1410000, 1700000), (6750000, 7000000)),
    2: ((840000, 1100000), (6850000, 7150000)),
    3: ((950000, 1180000), (7005000, 7263000)),
    4: ((960000, 1500000), (6000000, 6500000)),
    5: ((1000000, 1500000), (6500000, 7000000)),
    6: ((620000, 1050000), (6170000, 6980000)),
}
STORED_TIME_NOTE = "times: stored wall-clock times of the published runs"
SOURCE_NOTE = "reproduced from the stored results of Yeates et al. (2021)"


def _caption(fig, number, detail=""):
    """Figure caption line marking the figure as reproduced from the stored results."""
    text = f"Fig. {number}, {SOURCE_NOTE}" + (f"\n{detail}" if detail else "")
    fig.suptitle(text, fontsize=7.5, color=MUTED)


def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.size": 8,
            "axes.titlesize": 9,
            "axes.edgecolor": MUTED,
            "axes.labelcolor": INK,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.grid": False,
            "legend.frameon": False,
            "savefig.bbox": "tight",
        }
    )
    return plt


def _save(fig, output_dir, name):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{name}.png"
    fig.savefig(path, dpi=200)
    fig.clf()
    import matplotlib.pyplot as plt

    plt.close(fig)
    return path


def _scatter_algorithm(ax, key, x, y, colour=INK):
    style = MARKERS[key]
    size = style.get("size", 30)
    if style["hollow"]:
        ax.scatter(
            x,
            y,
            marker=style["marker"],
            s=size,
            facecolors="none",
            edgecolors=colour,
            linewidths=0.9,
        )
    else:
        ax.scatter(x, y, marker=style["marker"], s=size, color=colour, linewidths=0.9)
    if style.get("ring"):
        ax.scatter(x, y, marker="o", s=130, facecolors="none", edgecolors=colour, linewidths=0.9)


def _legend_handles(keys):
    """Legend entries ``(handles, labels)``; ringed markers are drawn with their ring."""
    from matplotlib.lines import Line2D

    handles, labels = [], []
    for key in keys:
        style = MARKERS[key]
        marker = Line2D(
            [],
            [],
            ls="none",
            marker=style["marker"],
            markersize=6,
            markerfacecolor="none" if style["hollow"] else INK,
            markeredgecolor=INK,
        )
        if style.get("ring"):
            ring = Line2D(
                [],
                [],
                ls="none",
                marker="o",
                markersize=12,
                markerfacecolor="none",
                markeredgecolor=INK,
            )
            handles.append((marker, ring))
        else:
            handles.append(marker)
        labels.append(NAMES[key])
    return handles, labels


def _tuple_handler():
    from matplotlib.legend_handler import HandlerTuple

    return {tuple: HandlerTuple(ndivide=1)}


def _null_formatter():
    from matplotlib.ticker import NullFormatter

    return NullFormatter()


def _performance_panel(ax, summary, keys, ylim, ylabel, title):
    for key in keys:
        s = summary[key]
        _scatter_algorithm(ax, key, s["mean_time_s"], s["percent_optimal"])
    ax.axhline(100, color=MUTED, lw=0.8, alpha=0.6, zorder=0)
    ax.set_xscale("log")
    ax.xaxis.set_minor_formatter(_null_formatter())
    ax.set_ylim(ylim)
    ax.set_xlabel("Average calc. time (s)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)


# --------------------------------------------------------------------------- Figs. 9, 10


def _random_sets_figure(sizes, ylim, word, number, output_dir):
    plt = _plt()
    fig, axes = plt.subplots(1, len(sizes), figsize=(2.4 * len(sizes), 3.6), layout="constrained")
    for ax, n in zip(axes, sizes, strict=True):
        s = S.random_set_summary(n)
        _performance_panel(
            ax,
            s["algorithms"],
            S.COMPARED,
            ylim,
            f"Percent {word}",
            f"Random graphs {n} sources\n(N={s['n_instances']})",
        )
    fig.legend(
        *_legend_handles(S.COMPARED),
        handler_map=_tuple_handler(),
        loc="outside lower center",
        ncol=5,
        fontsize=7,
    )
    _caption(fig, number, STORED_TIME_NOTE)
    return [_save(fig, output_dir, f"figure_{number:02d}")]


def figure_9(output_dir):
    """Percent optimal (exhaustive optimum) vs mean time, random networks with 4-8 sources."""
    return _random_sets_figure([4, 5, 6, 7, 8], (80, 101), "optimal", 9, output_dir)


def figure_10(output_dir):
    """Percent optimal* (best found) vs mean time, random networks with 9-28 sources."""
    return _random_sets_figure([9, 12, 18, 23, 28], (10, 105), "optimal*", 10, output_dir)


# --------------------------------------------------------------------------- Fig. 12


def figure_12(output_dir):
    """Grid-search comparison per cluster: percent optimal (cluster 1) / optimal* (2-5)."""
    plt = _plt()
    fig, axes = plt.subplots(2, 3, figsize=(8.5, 5.8), layout="constrained")
    ylims = {1: (90, 100.5), 2: (60, 102), 3: (60, 102), 4: (0, 105), 5: (0, 105)}
    for k, ax in zip(range(1, 6), axes.flat, strict=False):
        s = S.grid_summary(k)
        word = "optimal" if k == 1 else "optimal*"
        _performance_panel(
            ax, s["algorithms"], S.grid_algorithms(k), ylims[k], f"Percent {word}", f"Cluster {k}"
        )
    axes.flat[-1].axis("off")
    axes.flat[-1].legend(
        *_legend_handles(S.COMPARED), handler_map=_tuple_handler(), loc="center", fontsize=7
    )
    _caption(fig, 12, STORED_TIME_NOTE)
    return [_save(fig, output_dir, "figure_12")]


# --------------------------------------------------------------------------- Fig. 14


def figure_14(output_dir):
    """Mean time vs number of sources (log-log) with the power-law fits of Table 4."""
    plt = _plt()
    times = S.mean_times()
    fits = S.power_law_fits()
    fig, ax = plt.subplots(figsize=(4.6, 5.8), layout="constrained")
    n = np.array(S.FIT_SIZES, dtype=float)
    grid = np.geomspace(n.min(), n.max(), 50)
    for key in S.COMPARED:
        _scatter_algorithm(ax, key, n, times[key])
        ax.plot(
            grid, fits[key]["A"] * grid ** fits[key]["B"], color=MUTED, lw=0.6, alpha=0.7, zorder=0
        )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([6, 10, 20, 30])
    ax.set_xticklabels(["6", "10", "20", "30"])
    ax.set_xlabel("Number of sources")
    ax.set_ylabel("Time (s)")
    _caption(fig, 14, "mean stored times; lines: recomputed fits t = A·n^B (Table 4)")
    ax.legend(
        *_legend_handles(S.COMPARED), handler_map=_tuple_handler(), loc="upper left", fontsize=6
    )
    return [_save(fig, output_dir, "figure_14")]


# --------------------------------------------------------------------------- Fig. 16


def figure_16(output_dir):
    """Reduced Edge Turn: percent optimal* vs mean time of RET-ne, VSRET-ne, ET and VSET."""
    plt = _plt()
    s = S.reduced_edge_turn_summary()
    fig, ax = plt.subplots(figsize=(4.8, 4.2), layout="constrained")
    # Points at the same percentage are labelled alternately below and above, in time order
    # (starting above for the two top rows, which lie close together).
    seen = {}
    for key in sorted(S.REDUCED, key=lambda k: s[k]["mean_time_s"]):
        base = "shuffle_edge" if key.startswith("meta_edge") else "edge"
        x, y = s[key]["mean_time_s"], s[key]["percent_optimal"]
        _scatter_algorithm(ax, base, x, y)
        group = (base, y)
        below = seen.get(group, 0) % 2 == (0 if y < 85 else 1)
        seen[group] = seen.get(group, 0) + 1
        ax.annotate(
            S.label(key),
            (x, y),
            textcoords="offset points",
            xytext=(0, -14 if below else 9),
            ha="center",
            fontsize=6,
            color=INK,
        )
    ax.axhline(100, color=MUTED, lw=0.8, alpha=0.6, zorder=0)
    ax.set_xscale("log")
    ax.set_ylim(-8, 110)
    ax.set_xlabel("Average calc. time (s)")
    ax.set_ylabel("Percent optimal*")
    ax.set_title("Random graphs, 28 sources (N=10)")
    ax.legend(
        *_legend_handles(["edge", "shuffle_edge"]),
        handler_map=_tuple_handler(),
        loc="lower right",
        fontsize=6,
    )
    _caption(fig, 16, STORED_TIME_NOTE)
    return [_save(fig, output_dir, "figure_16")]


# --------------------------------------------------------------------------- maps


def web_mercator(lon, lat):
    """EPSG:4326 longitude/latitude (degrees) to EPSG:3857 x/y (metres)."""
    r = 6378137.0
    return r * math.radians(lon), r * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def _draw_border(ax):
    from matplotlib.collections import PolyCollection

    rings = PolyCollection(
        _border_rings(), closed=True, facecolor=BORDER_FACE, edgecolor=BORDER_EDGE, lw=0.4, zorder=0
    )
    ax.add_collection(rings, autolim=False)


_BORDER = []


#: Vertices of the border closer than this (metres) to the previously kept vertex are dropped
#: for drawing; far below the resolution of the printed maps.
BORDER_DRAW_TOLERANCE_M = 250.0


def _thin(ring, tolerance):
    kept = [ring[0]]
    for p in ring[1:-1]:
        if math.dist(p, kept[-1]) >= tolerance:
            kept.append(p)
    kept.append(ring[-1])
    return kept


def _border_rings():
    if not _BORDER:
        for ring in data.load_border():
            _BORDER.append(
                _thin([web_mercator(lon, lat) for lon, lat in ring], BORDER_DRAW_TOLERANCE_M)
            )
    return _BORDER


def _border_frame(margin=20000.0):
    xs = [x for ring in _border_rings() for x, _ in ring]
    ys = [y for ring in _border_rings() for _, y in ring]
    return (min(xs) - margin, max(xs) + margin), (min(ys) - margin, max(ys) + margin)


def _emitters():
    t = (
        data.load_emitters()
        .select(["spatial_cluster_euc", "geometry_x", "geometry_y", "size"])
        .to_pydict()
    )
    return t


def _map_axes(ax, frame=None):
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    if frame:
        ax.set_xlim(frame[0])
        ax.set_ylim(frame[1])
    else:
        ax.autoscale_view()


def _draw_network(
    ax, graph, max_flow, colour="#7a7a7a", scale=7.0, edges=None, zorder=2, alpha=1.0
):
    from matplotlib.collections import LineCollection

    edges = list(graph.edges) if edges is None else edges
    segments = [(graph.nodes[u]["pos"], graph.nodes[v]["pos"]) for u, v in edges]
    widths = [
        scale * math.sqrt(graph[u][v]["edge_cap"]) / math.sqrt(max_flow) + 0.2 for u, v in edges
    ]
    ax.add_collection(
        LineCollection(segments, linewidths=widths, colors=colour, zorder=zorder, alpha=alpha)
    )


def _lowest_cost_networks():
    out = {}
    for k in range(1, 6):
        ref = S.reference(f"grid_cluster_{k}", S.grid_algorithms(k))
        instance = min(ref, key=lambda i: ref[i][1])
        algorithm, cost = ref[instance]
        out[k] = (
            instance,
            algorithm,
            cost,
            data.load_stored_solution(f"grid_cluster_{k}", instance, algorithm),
        )
    return out


def figure_11(output_dir):
    """Left: source clusters. Right: lowest-cost network of each cluster (cheapest sink)."""
    plt = _plt()
    em = _emitters()
    networks = _lowest_cost_networks()
    max_flow = max(d["edge_cap"] for *_, g in networks.values() for _, _, d in g.edges(data=True))
    fig, axes = plt.subplots(1, 2, figsize=(9, 6.6), layout="constrained")
    for ax in axes:
        _draw_border(ax)
    for i, c in enumerate(em["spatial_cluster_euc"]):
        colour = CLUSTER_COLOURS.get(c, OTHER_EMITTERS)
        xy = (em["geometry_x"][i], em["geometry_y"][i])
        axes[0].scatter(
            *xy, s=em["size"][i], color=colour, edgecolors=INK, linewidths=0.3, alpha=0.85, zorder=3
        )
        if c in CLUSTER_COLOURS:
            axes[1].scatter(
                *xy,
                s=em["size"][i],
                color=colour,
                edgecolors=INK,
                linewidths=0.3,
                alpha=0.85,
                zorder=3,
            )
    for _, _, _, graph in networks.values():
        _draw_network(axes[1], graph, max_flow)
        sink = graph.nodes[0]["pos"]
        axes[1].scatter(*sink, marker="x", s=50, color="#c00000", zorder=4)
    from matplotlib.lines import Line2D

    handles = [
        Line2D(
            [],
            [],
            ls="none",
            marker="o",
            markerfacecolor=CLUSTER_COLOURS[k],
            markeredgecolor=INK,
            label=f"Cluster {k}",
        )
        for k in range(1, 6)
    ]
    handles.append(
        Line2D(
            [],
            [],
            ls="none",
            marker="o",
            markerfacecolor=OTHER_EMITTERS,
            markeredgecolor=INK,
            label="Other emitters",
        )
    )
    handles.append(Line2D([], [], ls="none", marker="x", color="#c00000", label="Lowest-cost sink"))
    fig.legend(handles=handles, loc="outside lower center", ncol=7, fontsize=7)
    axes[0].set_title("CO$_2$ source clusters (marker area ∝ emissions)")
    axes[1].set_title("Lowest-cost networks (line width ∝ √flow)")
    for ax in axes:
        _map_axes(ax, _border_frame())
    _caption(fig, 11, "stored solutions; EPSG:3857")
    return [_save(fig, output_dir, "figure_11")]


def figure_13(output_dir):
    """Example transformations from the grid search of cluster 2 (stored solutions)."""
    plt = _plt()
    ex = S.transformation_examples()
    fig, axes = plt.subplots(1, 4, figsize=(10, 3.4), layout="constrained")
    for p, panel in enumerate(("a", "b")):
        e = ex[panel]
        graphs = [
            data.load_stored_solution("grid_cluster_2", e["instance"], a)
            for a in (e["before"], e["after"])
        ]
        max_flow = max(d["edge_cap"] for g in graphs for _, _, d in g.edges(data=True))
        for j, (graph, key) in enumerate(zip(graphs, (e["before"], e["after"]), strict=True)):
            ax = axes[2 * p + j]
            _draw_network(ax, graph, max_flow, scale=4.0)
            xs = [graph.nodes[n]["pos"] for n in graph if n != 0]
            ax.scatter(*zip(*xs, strict=True), s=14, color="#b0369b", zorder=3)
            ax.scatter(*graph.nodes[0]["pos"], s=40, color=INK, zorder=3)
            hv = [graph.nodes[n]["pos"] for n, d in graph.degree if d > 2]
            if hv:
                ax.scatter(
                    *zip(*hv, strict=True),
                    s=160,
                    facecolors="none",
                    edgecolors=INK,
                    linestyles="--",
                    zorder=4,
                )
            title = f"{panel}) {S.label(key)}"
            if j == 1:
                title += f"   {e['saving_percent']:+.2f}%"
            ax.set_title(title, fontsize=8)
            _map_axes(ax)
    _caption(
        fig,
        13,
        "cluster 2, sinks 10 (a) and 1190 (b); black: sink; magenta: sources; "
        "dashed circles: high-valency nodes; line width ∝ √flow; cost change from stored costs",
    )
    return [_save(fig, output_dir, "figure_13")]


def figure_15(output_dir):
    """95-node network (cluster 6): solutions compared with the lowest-cost one (VSET)."""
    plt = _plt()
    import networkx as nx  # noqa: F401  (graphs are networkx objects)

    from ..network import starting_tree

    table5 = S.large_graph_summary()
    graphs = {
        a: data.load_stored_solution("large_graph_cluster_6", 0, a)
        for a in ("local", "vns", "delta", "edge", "tabu", "shuffle_edge")
    }
    graphs["MST"] = starting_tree(data.load_network("large_graph_cluster_6", 0))
    best = {frozenset(e) for e in graphs["shuffle_edge"].edges}
    max_flow = max(d["edge_cap"] for g in graphs.values() for _, _, d in g.edges(data=True))
    em = _emitters()
    frame = FRAMES[6]
    order = ["local", "vns", "delta", "edge", "tabu", "sources", "MST", "shuffle_edge"]
    fig, axes = plt.subplots(2, 4, figsize=(10, 9.4), layout="constrained")
    for ax, key in zip(axes.flat, order, strict=True):
        _draw_border(ax)
        if key == "sources":
            sel = [i for i, c in enumerate(em["spatial_cluster_euc"]) if c == 6]
            ax.scatter(
                [em["geometry_x"][i] for i in sel],
                [em["geometry_y"][i] for i in sel],
                s=[em["size"][i] for i in sel],
                color="#f2a600",
                edgecolors=INK,
                linewidths=0.3,
                alpha=0.85,
            )
            ax.set_title("Sources", fontsize=8)
        else:
            g = graphs[key]
            same = [e for e in g.edges if frozenset(e) in best]
            diff = [e for e in g.edges if frozenset(e) not in best]
            _draw_network(ax, g, max_flow, scale=5.0, edges=same, alpha=0.85)
            _draw_network(
                ax, g, max_flow, colour="#d62728", scale=5.0, edges=diff, zorder=3, alpha=0.8
            )
            xs = [g.nodes[n]["pos"] for n in g if n != 0]
            ax.scatter(*zip(*xs, strict=True), s=3, color=INK, zorder=4)
            ax.scatter(*g.nodes[0]["pos"], marker="s", s=60, color=INK, zorder=5)
            diff_pct = table5[key]["cost_difference_percent"]
            name = "MST" if key == "MST" else S.label(key)
            note = "lowest cost" if key == "shuffle_edge" else f"{diff_pct:+.2f}%"
            ax.set_title(f"{name}  ({note})", fontsize=8)
        _map_axes(ax, frame)
    _caption(
        fig,
        15,
        "grey: pipelines shared with the lowest-cost (VSET) network; red: differences; "
        "line width ∝ √flow; cost differences from stored costs (MST recomputed)",
    )
    return [_save(fig, output_dir, "figure_15")]


# --------------------------------------------------------------------------- Figs. 17-21


def _zone_colours(n):
    import matplotlib

    base = [matplotlib.colormaps["tab20"](i) for i in range(20)]
    return [base[(i * 7) % 20] for i in range(n)]


def grid_map_figure(cluster, output_dir):
    """Grid-search maps of one cluster (Figs. 17-21).

    One panel per algorithm: sinks where the algorithm is not optimal (optimal* for clusters
    2-5), coloured by its cost increase over the reference (%). For clusters 1-3 a panel of the
    reference ("isomorphic") zones: sinks with the same optimal edge set share a colour. Last
    panel: reference cost of every sink, normalised by its minimum (cross: cheapest sink).
    """
    plt = _plt()
    dataset = f"grid_cluster_{cluster}"
    algorithms = S.grid_algorithms(cluster)
    cost, _, topo = S._stored(dataset)
    ref = S.reference(dataset, algorithms)
    ids = data.instance_ids(dataset)
    inst = data.read_table(dataset, "instances").to_pydict()
    xy = np.array([inst["geometry_x"], inst["geometry_y"]]).T
    ref_cost = np.array([ref[i][1] for i in ids])
    increase = {
        a: np.array([100 * (cost[(i, a)] - ref[i][1]) / ref[i][1] for i in ids]) for a in algorithms
    }
    not_opt = {a: np.array([topo[(i, a)] != topo[(i, ref[i][0])] for i in ids]) for a in algorithms}
    vmax = max(float(v.max()) for v in increase.values())

    zones = cluster in (1, 2, 3)
    n_panels = len(algorithms) + (1 if zones else 0) + 1
    ncols = 4 if n_panels > 9 else 3
    nrows = math.ceil(n_panels / ncols)
    (x0, x1), (y0, y1) = FRAMES[cluster]
    panel_w = 2.4
    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=(panel_w * ncols + 0.4, (panel_w * (y1 - y0) / (x1 - x0) + 0.45) * nrows + 1.0),
        layout="constrained",
    )
    em = _emitters()
    sel = [i for i, c in enumerate(em["spatial_cluster_euc"]) if c == cluster]
    size = {1: 4, 2: 6, 3: 8, 4: 40, 5: 70}[cluster]
    panels = list(algorithms) + (["zones"] if zones else []) + ["cost"]
    for ax, key in zip(axes.flat, panels, strict=False):
        _draw_border(ax)
        if key == "zones":
            edge_sets = [topo[(i, ref[i][0])] for i in ids]
            index = {}
            zone = [index.setdefault(e, len(index)) for e in edge_sets]
            colours = _zone_colours(len(index))
            ax.scatter(
                xy[:, 0],
                xy[:, 1],
                marker="s",
                s=size,
                color=[colours[z] for z in zone],
                linewidths=0,
            )
            ax.set_title(
                f"{'Optimal' if cluster == 1 else 'Optimal*'}\nisomorphic zones ({len(index)})",
                fontsize=8,
            )
        elif key == "cost":
            sc = ax.scatter(
                xy[:, 0],
                xy[:, 1],
                marker="s",
                s=size,
                c=ref_cost / ref_cost.min(),
                cmap="cividis",
                linewidths=0,
            )
            j = int(np.argmin(ref_cost))
            ax.scatter(*xy[j], marker="x", s=25, color="#d62728", zorder=5)
            cbar = fig.colorbar(sc, cax=ax.inset_axes([1.03, 0.1, 0.05, 0.8]))
            cbar.set_label("Cost / min cost", fontsize=7)
            cbar.ax.tick_params(labelsize=6)
            ax.set_title(f"{'Optimal' if cluster == 1 else 'Optimal*'}\ncost", fontsize=8)
        else:
            m = not_opt[key]
            ax.scatter(
                xy[m, 0],
                xy[m, 1],
                marker="s",
                s=size,
                c=increase[key][m],
                cmap="Reds",
                vmin=0,
                vmax=vmax,
                edgecolors=INK,
                linewidths=0.2,
            )
            ax.set_title(f"{S.label(key)}\n{100 * m.sum() / len(ids):.1f}% non-optimal", fontsize=8)
        ax.scatter(
            [em["geometry_x"][i] for i in sel],
            [em["geometry_y"][i] for i in sel],
            s=[em["size"][i] for i in sel],
            color=CLUSTER_COLOURS[cluster],
            edgecolors=INK,
            linewidths=0.4,
            alpha=0.85,
            zorder=4,
        )
        _map_axes(ax, FRAMES[cluster])
    for ax in list(axes.flat)[len(panels) :]:
        ax.axis("off")
    import matplotlib as mpl

    reference = "optimal" if cluster == 1 else "optimal*"
    fig.colorbar(
        mpl.cm.ScalarMappable(mpl.colors.Normalize(0, vmax), "Reds"),
        ax=axes,
        location="bottom",
        shrink=0.5,
        aspect=40,
        label=f"Cost increase vs. {reference} (%)",
    )
    number = 16 + cluster
    _caption(fig, number, f"cluster {cluster} grid search; stored solutions")
    return [_save(fig, output_dir, f"figure_{number:02d}")]


def figure_17(output_dir):
    return grid_map_figure(1, output_dir)


def figure_18(output_dir):
    return grid_map_figure(2, output_dir)


def figure_19(output_dir):
    return grid_map_figure(3, output_dir)


def figure_20(output_dir):
    return grid_map_figure(4, output_dir)


def figure_21(output_dir):
    return grid_map_figure(5, output_dir)


# --------------------------------------------------------------------------- Fig. 8


def figure_8(output_dir):
    """Original Fig. 8 of the paper (not regenerated; see the attribution file)."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    source = Path(str(files("network_design") / "data" / "figures"))
    paths = []
    for name in ("figure_08_original.jpg", "figure_08_original.txt"):
        target = output_dir / name
        shutil.copyfile(source / name, target)
        paths.append(target)
    return paths


FIGURES = {
    8: figure_8,
    9: figure_9,
    10: figure_10,
    11: figure_11,
    12: figure_12,
    13: figure_13,
    14: figure_14,
    15: figure_15,
    16: figure_16,
    17: figure_17,
    18: figure_18,
    19: figure_19,
    20: figure_20,
    21: figure_21,
}
