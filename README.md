# network-design

Heuristics and metaheuristics for minimum-cost pipeline network design, with the research data
and the figure and table scripts of

> Yeates, C., Schmidt-Hattenberger, C., Weinzierl, W., & Bruhn, D. (2021).
> Heuristic Methods for Minimum-Cost Pipeline Network Design – a Node Valency Transfer
> Metaheuristic. *Networks and Spatial Economics*, 21(4), 839–871.
> https://doi.org/10.1007/s11067-021-09550-9

Planning linked infrastructure such as CO₂ pipeline networks requires low-cost tree layouts
that collect flow from many sources and deliver it to one sink. Pipeline cost grows with
length and, sub-linearly, with the transported flow. Because the network topology determines
the flows, the optimisation problem is non-linear and combinatorial.

The paper:
- compares established network-design heuristics and metaheuristics on this problem;
- introduces the **High Valency Shuffle (HVS)** metaheuristic, which moves all edges of a
  high-valency node to a nearby node in one step;
- evaluates the methods on random networks and on clusters of German industrial CO₂ emitters.

This package provides:
- the algorithms as used for the paper;
- the stored instances and results of every experiment;
- one command that regenerates the paper's figures and tables from those stored results.

![Fig. 11: CO₂ source clusters in Germany and the lowest-cost networks found for each cluster](docs/images/figure_11.png)

## Problem

Given sources with supplies $C_i > 0$ and one sink with supply $-\sum_i C_i$, find the spanning
tree $T$ on these nodes, without Steiner nodes, that minimises

$$ \mathrm{cost}(T) = \sum_{(i,j) \in T} q_{ij}^{\,0.6}\, l_{ij} $$

where:
- $l_{ij}$ is the Euclidean length of the edge;
- $q_{ij}$ is its flow, which equals the net supply of the subtree it connects.

The concave exponent rewards bundling flows into shared trunk lines. Every algorithm starts
from the Euclidean minimum spanning tree. Details and modelling assumptions are in
[docs/problem.md](docs/problem.md).

## Algorithms

| Abbr. | Method | Function |
|---|---|---|
| LS | Local Search (steepest descent, cycle moves) | `local_search` |
| DC, NDC | Delta Change and Nested Delta Change (first descent, random order) | `delta_change`, `delta_change_recursive` |
| ET, NET, RET-ne | Edge Turn, Nested and Reduced Edge Turn | `edge_turn`, `edge_turn_recursive`, `edge_turn_closest` |
| VNS | Variable Neighbourhood Search | `vns` |
| Tabu | Tabu Search | `tabu` |
| VSLS, VSDC, VSET, VSRET-ne | High Valency Shuffle around LS, DC, ET or RET-ne | `high_valency_shuffle_*` |
| optimal | exhaustive enumeration of all trees (Prüfer sequences) | `optimal_from_prufer_sequence` |

Each function takes a tree and a cost function and returns `(tree, cost)`.
[docs/algorithms.md](docs/algorithms.md) describes:
- every method, and how HVS works;
- the implementation details that affect results:
  - VNS uses a single-move neighbourhood;
  - VNS and Tabu stop on wall-clock budgets;
  - DC uses a randomised node order;
  - HVS reattaches an isolated node to its nearest node;
- run times and empirical complexity.

![Fig. 13: two improvements found by High Valency Shuffle in grid cluster 2](docs/images/figure_13.png)

## Installation

Requires Python 3.12 or later and [uv](https://docs.astral.sh/uv/). From a checkout of this
repository:

```bash
uv sync --all-extras    # locked dependencies, including plotting (matplotlib) and spatial (shapely) extras
uv run network-design --help
```

Without uv, run `pip install ".[plot,spatial]"`.

The core package needs only networkx, numpy and pyarrow. The research data is part of the
package, so nothing is downloaded at run time.

## Example

```python
import network_design as nd

network = nd.load_network("random_7_sources", 3)  # a stored instance: 7 sources and a sink
tree = nd.starting_tree(network)  # Euclidean minimum spanning tree with flows
solution, cost = nd.high_valency_shuffle_edge_turn(tree, nd.cost_capacity)  # VSET
print(round(cost, 4))  # 4899.4174, the stored exhaustive optimum of this instance

# Your own network: (label, (x, y), supply); supplies sum to zero, the sink is negative
own = nd.build_network([("a", (0, 0), 120.0), ("b", (4, 1), 30.0), ("sink", (3, 3), -150.0)])
solution, cost = nd.local_search(nd.starting_tree(own), nd.cost_capacity)
print(list(solution.edges(data="edge_cap")))
```

More in [`examples/`](examples/):
- `quickstart.py`;
- `custom_network.py`;
- `random_instances.py`.

## Reproducing the figures and tables

```bash
uv run network-design all --output publication-output   # Figs. 8–21, Tables 2–5 (about 20 s)
uv run network-design figure 12 17 -o out               # selected figures (PNG)
uv run network-design table 4 5 -o out                  # selected tables (CSV and Markdown)
uv run network-design solve grid_cluster_1 100 VSET     # one new run, compared with the stored one
```

**What the figures show.**
- They are computed from the stored results of the published runs; no optimisation is
  re-run.
- The caption line of every figure says that it is reproduced from the stored results.
- Fig. 8 is included as published, with attribution, because the inputs needed to redraw it
  are not part of the data.

**How values are labelled.** Tables keep three kinds of value apart:
- **stored**: from the research data;
- **recomputed**: e.g. the power-law fits;
- **published**: the numbers as printed.

A few printed values differ from those computed from the data. These differences are listed in
[docs/reproducing.md](docs/reproducing.md).

![Fig. 9: percentage of optimal solutions against mean run time on random networks with 4–8 sources](docs/images/figure_09.png)

## Data

Every research dataset of the paper is included (about 12 MB), with per-dataset metadata, units,
provenance and SHA-256 checksums.

| Datasets | Content |
|---|---|
| `random_4_sources` … `random_28_sources` (10 sets) | random networks on the unit square, results of all algorithms; exhaustive optimum for 4–8 sources |
| `grid_cluster_1` … `grid_cluster_5` | grid searches over candidate sink locations around five German emitter clusters (EPSG:3857) |
| `large_graph_cluster_6` | the 95-node network of Sect. 4.2 |
| `reduced_edge_turn_28_sources` | the RET-ne and VSRET-ne study of Sect. 4.3 |
| emitter table, outline of Germany | GeoPackage, Parquet and shapefile |

```python
from network_design import data

data.list_datasets()
data.load_stored_solution("grid_cluster_2", 10, "shuffle_edge")
```

See [docs/data.md](docs/data.md) for the schema, units and provenance.

## Documentation

- [docs/problem.md](docs/problem.md): problem definition, cost model, assumptions
- [docs/algorithms.md](docs/algorithms.md): algorithms, High Valency Shuffle, implementation details, complexity
- [docs/data.md](docs/data.md): datasets, schema, units, provenance
- [docs/reproducing.md](docs/reproducing.md): figures and tables, stored results versus new runs, differences from the printed paper
- [docs/testing.md](docs/testing.md): standard tests and the extended regression

## Tests

```bash
uv run pytest               # standard suite, about a minute
uv run pytest -m extended   # regression against 9,430 published runs, a few CPU-minutes
uv run ruff check .
```

## Citation and authorship

If you use this software or data, please cite the article above. Authorship differs between
the two:
- the **article** is by C. Yeates, C. Schmidt-Hattenberger, W. Weinzierl and D. Bruhn;
- the **software** is by Christopher Yeates.

[`CITATION.cff`](CITATION.cff) gives both.

## Third-party material

- Fig. 8 is reproduced unchanged from the article. The article is published open access under
  the Creative Commons Attribution 4.0 International License (© The Author(s) 2021). See
  `src/network_design/data/figures/figure_08_original.txt`.
- For the sources of the emitter table and of the outline of Germany, see
  [docs/data.md](docs/data.md#provenance).
