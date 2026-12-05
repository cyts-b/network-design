# Reproducing the figures and tables

```bash
network-design all -o out                  # everything below, about 20 s
network-design figure 9 10 -o out/figures
network-design table 4 5 sink-range fig13-metrics -o out/tables
```

The figures need the `plot` extra (matplotlib).

## Stored, recomputed and published values

Every output is computed from the **stored results** of the published runs. Nothing is
re-optimised. Outputs keep three kinds of value apart:

- **stored**: taken from the research datasets. These are the costs, topologies and wall-clock
  times of the published runs.
- **recomputed**: derived here from stored values or stored instances, e.g. the power-law fits
  of Table 4, or the cost of the minimum spanning tree in Table 5 (which the datasets do not
  store).
- **published**: the number as printed in the paper. It is listed only for comparison, never
  used in a computation.

CSV column names carry the suffixes `_stored`, `_recomputed` and `_published`, and the
Markdown tables give notes. Figure titles say which values are stored.

### Definitions

- **Percent optimal.** The share of instances on which an algorithm's solution has exactly the
  reference's undirected edge set.
- **Reference.**
  - It is the stored exhaustive optimum where one exists: random sets with 4–8 sources, grid
    cluster 1.
  - Otherwise it is **optimal\***, the cheapest stored solution among the compared
    algorithms. On ties, the first in the order LS, VNS, Tabu, DC, NDC, ET, NET, VSET, VSDC,
    VSLS wins.
  - Equal objective values with different topologies therefore count as non-optimal.

## Outputs

| Output | Content | Data |
|---|---|---|
| Table 2 | emitters, distinct locations and nodes per cluster | emitter table |
| Table 3 | omitted algorithms, sink locations, guaranteed optimum per grid search | grid datasets |
| Table 4 | power-law fits t = A·n^B (recomputed) next to the published values | random sets, stored times |
| Table 5 | cluster 6: predicted time (recomputed fit at n = 94), measured time (stored), cost difference to VSET (stored; MST recomputed) | `large_graph_cluster_6` |
| `sink-range` | cost increase between the cheapest and the dearest sink location per cluster (Appendix) | grid datasets |
| `fig13-metrics` | cost change and distances d1 (Eq. 6), d2 (Eq. 7) of the two Fig. 13 examples | `grid_cluster_2` |
| Fig. 8 | included as published (see below) | |
| Figs. 9, 10 | percent optimal / optimal* vs mean time, random sets | random sets |
| Fig. 11 | source clusters; lowest-cost network of each cluster at its cheapest sink | emitters, grid datasets |
| Fig. 12 | percent optimal (cluster 1) / optimal* (2–5) vs mean time | grid datasets |
| Fig. 13 | two example transformations in cluster 2, high-valency nodes marked | `grid_cluster_2` |
| Fig. 14 | mean time vs number of sources (log–log) with the recomputed fits | random sets |
| Fig. 15 | cluster-6 solutions compared with the lowest-cost (VSET) network | `large_graph_cluster_6` |
| Fig. 16 | RET-ne and VSRET-ne vs ET and VSET | `reduced_edge_turn_28_sources` |
| Figs. 17–21 | grid-search maps per cluster: non-optimal sinks and their cost increase, zones of identical optimal topology (clusters 1–3), reference cost per sink | grid datasets |

The figures reproduce the content of the paper's figures from the data; layout, colours and
styling differ. Each figure carries a caption line stating that it is reproduced from the
stored results. Fig. 8 is the only original publication material, and its file name ends in
`_original`.

Further differences in presentation:
- For clusters 2–5 the y axes of Fig. 12 and the colour-bar labels of Figs. 18–21 say
  "optimal\*".
- In Figs. 17–19, zones of identical optimal topology get colours from a fixed palette, in
  order of first appearance.

**Fig. 8** compares the distribution of emitter capacities with that of the random generator.
It is included unchanged from the published article (CC BY 4.0) and is not regenerated. The
sample size, the random draws, the histogram binning and the exact subset of emitters shown
are not recorded with the data.

The ingredients are available:
- `data.load_emitters()["em_mean"]`;
- `network_design.instances.random_instance`.

## Differences between the data and the printed paper

Recomputing from the stored results reproduces the published figures and tables, with the
exceptions below. In each case the package reports the value computed from the data and
lists the printed value alongside it.

| Where | Printed | From the stored data |
|---|---|---|
| Table 4, VSET A | 2.97 × 10⁻⁴ | 2.378 × 10⁻⁴. Table 5's printed VSET prediction (30.66 h) agrees with this value; 2.97 × 10⁻⁴ would give about 38 h |
| Table 4, NDC ("DCN") B | 5.32 | 5.610 |
| Tables 4–5, precision | two decimals | Table 4 values are truncated; Table 5 values are partly rounded, partly truncated. Comparisons allow one unit in the last printed digit |
| Appendix, sink-location cost range | "up to almost 180%" | 166.4% (cluster 1), 206.6% (2), 87.8% (3), 89.8% (4), 52.1% (5) |
| Fig. 13b, cost label | −0.4% | −0.044% (VSLS → NDC, sink 1190) |
| Fig. 17 caption | LS, ET and DC each have one non-optimal sink | NDC is also non-optimal at the same sink |
| Sect. 3.2 | nested algorithms omitted for clusters 3, 4 and 5 | omitted for clusters 4 and 5 (Table 3); cluster 3 includes NDC and NET |

Other notes on the text:
- Table 4 writes NDC and NET as "DCN" and "ETN".
- In Sect. 3.2, "Fig. 9" refers to the capacity distribution of Fig. 8.
- Eq. 4 and Eq. 5 differ in sign convention. Flows are subtree supply magnitudes (Eq. 5).
- Table 1 describes reattaching the transferred node to the target node. The published runs
  reattach it to its nearest node ([algorithms.md](algorithms.md#high-valency-shuffle-hvs)).
- Sect. 2.3.3 describes VNS with an increasing radius. The published runs use k = 1
  ([algorithms.md](algorithms.md#the-algorithms)).
- Sect. 2.3.1 restricts DC to the closest nodes. The published runs consider all non-adjacent
  nodes.

## Stored results versus new runs

The stored results are the published experiments. Use them to inspect or reanalyse the paper's
results:

```python
from network_design import data

tree = data.load_stored_solution("grid_cluster_3", 500, "shuffle_edge")
```

**New runs** use the same code, from the stored instances or new ones:

```bash
network-design solve grid_cluster_1 100 VSET     # also compares with the stored run
```

```python
import network_design as nd

tree = nd.starting_tree(nd.load_network("random_8_sources", 42))
solution, cost = nd.edge_turn(tree, nd.cost_capacity)
```

What to expect from a new run:

- **Deterministic algorithms** (LS, ET, NET, RET, VSLS, VSET, VSRET, the exhaustive
  optimum):
  - On the stored instances they reproduce the stored topologies and flows.
  - Costs agree to about 1e-15 relative, and are usually bitwise equal.
  - The tests check this on 9,430 runs ([testing.md](testing.md)).
- **Stochastic and time-budgeted algorithms** (DC, NDC, VSDC, VNS, Tabu):
  - A new run is a new sample. The published runs were unseeded, and VNS and Tabu stop after
    10× the Local Search wall-clock time.
  - Per-instance results can differ from the stored ones. Summary statistics over many
    instances are the comparable quantity.
  - VNS and Tabu results also depend on machine speed and load.
- **Run times** depend on the machine. Stored times come from the published runs.
- **Scale.** Re-running a full experiment is expensive: random sets up to 28 sources, five
  grid searches, the 95-node network. Single runs on cluster 6 took up to about 25 h. See
  [algorithms.md](algorithms.md#complexity-and-run-times).
- **New instances.** `network_design.instances` generates instances like the paper's:
  `random_instances`, `cluster_network`, `sink_grid`, `weighted_centroid`.
