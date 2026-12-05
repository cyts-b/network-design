# network-design

Algorithms, research data and figure/table scripts for

> Yeates, C., Schmidt-Hattenberger, C., Weinzierl, W., & Bruhn, D. (2021).
> Heuristic Methods for Minimum-Cost Pipeline Network Design – a Node Valency Transfer
> Metaheuristic. *Networks and Spatial Economics*, 21(4), 839–871.
> https://doi.org/10.1007/s11067-021-09550-9

The paper compares heuristics and metaheuristics for designing minimum-cost capacitated tree
networks without Steiner nodes. Examples are CO₂ pipeline networks that collect flow from many
sources to one sink. The paper also introduces the **High Valency Shuffle (HVS)**
metaheuristic, which transfers the edges of high-valency nodes to nearby nodes.

This package provides:

- **Algorithms.** The algorithms are implemented as they were run for the paper:
  - Local Search (LS), Delta Change (DC) and Nested Delta Change (NDC);
  - Edge Turn (ET), Nested Edge Turn (NET) and Reduced Edge Turn (RET-ne);
  - Variable Neighbourhood Search (VNS) and Tabu Search;
  - the HVS metaheuristics VSLS, VSDC, VSET and VSRET-ne;
  - the exhaustive optimum by Prüfer-sequence enumeration;
  - the instance generators of the paper.
- **Research datasets** of the paper, in portable formats (Parquet, GeoPackage, JSON metadata):
  - the stored instances, solutions, costs and run times of every published experiment;
  - the emitter table and the outline of Germany.
- **Figures 8–21 and Tables 2–5** of the paper, computed from the stored results. Values
  are labelled as *stored*, *recomputed* or *published*.

## Installation

Python 3.12 or later. With [uv](https://docs.astral.sh/uv/), from a checkout of this
repository:

```bash
uv sync --all-extras          # core + plotting (matplotlib) + spatial (shapely) extras
uv run network-design --help
```

With pip, into an existing environment:

```bash
pip install ".[plot,spatial]"
```

The core package needs only networkx, numpy and pyarrow. The `plot` extra is needed to draw
figures, and the `spatial` extra to generate the sink grids of the grid searches. The research
datasets are part of the package; nothing is downloaded at run time.

## Quick start

```python
import network_design as nd

network = nd.load_network("random_7_sources", 3)  # a stored instance: 7 sources + sink
tree = nd.starting_tree(network)  # Euclidean minimum spanning tree with flows
solution, cost = nd.high_valency_shuffle_edge_turn(tree, nd.cost_capacity)  # VSET
print(cost)  # 4899.417..., the stored optimum
```

Your own network: nodes are `(label, (x, y), supply)`, with positive supplies for sources and
a negative supply for the sink, summing to zero.

```python
network = nd.build_network(
    [("a", (0, 0), 120.0), ("b", (4, 1), 30.0), ("c", (5, 4), 60.0), ("sink", (3, 3), -210.0)]
)
solution, cost = nd.local_search(nd.starting_tree(network), nd.cost_capacity)
for u, v, flow in solution.edges(data="edge_cap"):
    print(u, v, flow)
```

More in [`examples/`](examples/):
- `quickstart.py`: three algorithms against the stored results;
- `custom_network.py`: your own nodes, VSET and the exhaustive optimum;
- `random_instances.py`: new random instances.

## Command line

```bash
network-design datasets                         # list the research datasets
network-design algorithms                       # list the algorithms
network-design solve random_7_sources 3 VSET    # run one algorithm; compare with the stored run
network-design table 4 5 -o out/tables          # paper tables (CSV + Markdown)
network-design figure 12 17 -o out/figures      # paper figures (PNG)
network-design all -o out                       # every figure and table (about 20 s)
```

Figures and tables are computed from the **stored** results of the published runs. No
optimisation is re-run, and the stored wall-clock times are used as published. See
[docs/reproducing.md](docs/reproducing.md) for:
- what each output shows;
- where recomputed values differ from the printed ones;
- how to re-run experiments.

## Documentation

| | |
|---|---|
| [docs/problem.md](docs/problem.md) | problem definition, cost model, assumptions |
| [docs/algorithms.md](docs/algorithms.md) | every algorithm, including how HVS works, implementation details, complexity and run times |
| [docs/data.md](docs/data.md) | datasets: schema, units, provenance, loaders |
| [docs/reproducing.md](docs/reproducing.md) | figures and tables, stored results vs. new runs, known differences from the printed paper |
| [docs/testing.md](docs/testing.md) | standard and extended tests |

## Tests

```bash
uv run pytest                 # standard suite, under a minute
uv run pytest -m extended     # extended regression against the published runs, a few CPU-minutes
uv run ruff check .
```

## Citation

If you use this software or data, please cite the paper above. [`CITATION.cff`](CITATION.cff)
gives the citation for the paper and for the software.

## Third-party material

- Fig. 8 is included as published in the article. The article is published open access under
  the Creative Commons Attribution 4.0 International License (© The Author(s) 2021). See
  `src/network_design/data/figures/figure_08_original.txt`.
- For the sources of the emitter table and of the outline of Germany, see
  [docs/data.md](docs/data.md#provenance).
