# Research data

The package contains the stored instances and results of every experiment of the paper, the
emitter table, and the outline of Germany used in the maps. Everything lives in
`src/network_design/data/` (about 12 MB), is installed with the package, and is listed with
its SHA-256 in `data/SHA256SUMS`.

## Datasets

| Dataset | Instances | Algorithms | Paper |
|---|---|---|---|
| `random_4_sources` … `random_8_sources` | 10000, 2000, 1000, 100, 100 | 10 + optimum | Sect. 3.1, Fig. 9, Fig. 14, Table 4 |
| `random_9_sources`, `random_12_sources`, `random_18_sources`, `random_23_sources`, `random_28_sources` | 200, 50, 50, 20, 10 | 10 | Sect. 3.1, Fig. 10, Fig. 14, Table 4 |
| `grid_cluster_1` | 1666 sink locations | 10 + optimum | Sect. 3.2, Tables 2–3, Figs. 11, 12, 17 |
| `grid_cluster_2`, `grid_cluster_3` | 1193, 1076 | 10 | Figs. 11, 12, 18, 19 |
| `grid_cluster_4`, `grid_cluster_5` | 125, 65 | 8 (no NDC, NET) | Figs. 11, 12, 20, 21 |
| `large_graph_cluster_6` | 1 (95 nodes) | LS, DC, ET, VSET, Tabu, VNS | Sect. 4.2, Table 5, Fig. 15 |
| `reduced_edge_turn_28_sources` | 10 | ET, VSET, RET-ne, VSRET-ne (ne = 3…15) | Sect. 4.3, Fig. 16 |

The random sets with 4–8 sources and grid cluster 1 include the exhaustive optimum
(algorithm key `opt`).

`network-design datasets` lists the datasets. `data.metadata(name)` returns each dataset's
description, generation parameters, units, paper references, provenance and table checksums.

## Loaders

```python
from network_design import data

data.list_datasets()
data.instance_ids("grid_cluster_2")
network = data.load_network("grid_cluster_2", 10)  # nodes only, original order
tree = data.load_stored_solution("grid_cluster_2", 10, "shuffle_edge")  # published solution
data.stored_cost("grid_cluster_2", 10, "shuffle_edge")
data.load_solutions("random_7_sources")  # pyarrow.Table: cost, time per run
data.read_table("random_7_sources", "edges")  # any table; .to_pandas() if pandas is installed
data.load_emitters()  # emitter table (pyarrow.Table)
data.load_border()  # outline of Germany: rings of (lon, lat)
```

Stored solutions are rebuilt with:
- the nodes in their original order;
- the edges in their stored order and orientation;
- the stored flows.

Integer node labels are loaded as integers. When the original runs held the sink supply as a
`numpy.float64`, the loaded sink supply has that type too.

## Tables (Parquet), per result dataset

| Table | Columns | Content |
|---|---|---|
| `instances` | `instance`, `index_label`; grid: `geometry_x`, `geometry_y`, `geometry_wkb` (sink location); cluster 6: also `cap` | one row per instance |
| `nodes` | `instance`, `node_order`, `node_label`, `node_label_type` (`int`/`str`), `x`, `y`, `cap` | nodes in their original order |
| `solutions` | `instance`, `algorithm`, `cost`, `time_s`, `color_iso`, `not_opt`, `n_edges` | stored objective and wall-clock time of each run; `color_iso` and `not_opt` are present only where the original results stored them (clusters 4 and 5), otherwise null |
| `edges` | `instance`, `algorithm`, `edge_order`, `u`, `v`, `edge_cap`, `weight`, `adj_pos_u`, `adj_pos_v` | tree edges in stored order; `u`, `v` are `node_order` indices; `edge_cap` is the flow; `weight` the stored length attribute (null where absent); `adj_pos_*` the position in each endpoint's adjacency list |
| `node_overrides` | `instance`, `algorithm`, `node_order`, `x`, `y`, `cap` | node values of individual runs that differ from `nodes` |

`node_overrides` has two rows, both for cluster 6. The Tabu and VNS results were produced in a
separate run, whose sink position differs from that of the other runs by about 1e-9 m.

Grid datasets also contain `sink_locations.gpkg`, a GeoPackage of the candidate sink points
in EPSG:3857.

## Units and coordinates

| Quantity | Random instances | German instances |
|---|---|---|
| `x`, `y` | unit square, dimensionless | EPSG:3857 (Web Mercator) metres |
| `cap` (supply) | (100 U)³, dimensionless | t CO₂/yr, mean of 2015–2017 |
| `edge_cap` (flow) | as supply | t CO₂/yr |
| `cost` | flow^0.6 × length | (t CO₂/yr)^0.6 × projected m |
| `time_s` | wall-clock seconds of the published run | same |

Lengths are Euclidean distances in the projected coordinates. See
[problem.md](problem.md#assumptions-and-modelling-choices) for the projection's effect.

**Run times.**
- `time_s` is the run time of the published runs on the authors' hardware, with several
  workers in parallel.
- It is used as stored for Figs. 9–16 and Tables 4–5.
- New runs on other hardware give different times.

## Instance generation

The stored instances are authoritative. `network_design.instances` contains the generators
that produced them.

**Random sets.**
- `random_instances(n_sources, n_instances)` seeds Python's `random` with `n_sources` and
  draws the instances in order.
- Positions regenerate exactly.
- A small fraction of supplies can differ in the last bit, because the platform's `pow`
  (`x ** 3`) is not correctly rounded on every platform.

**German instances.**
- `cluster_sources(k)` returns the emitters of cluster `k`, with co-located emitters merged
  into one source.
- `sink_grid(k)` returns the candidate sink points (requires `shapely`): a regular grid
  inside the convex hull of the sources, buffered by 50,000 projected metres. There are
  60, 40, 40, 15 and 10 points across clusters 1–5.
- `cluster_network(k, sink)` builds the network for a given sink.
- `weighted_centroid(6)` gives the cluster-6 sink.

## Emitter table

`data.load_emitters()` returns the emitter table, also available as `emitters/emitters.gpkg`.

- **Content.**
  - 299 German industrial installations covered by the EU Emissions Trading System.
  - Columns:
    - identifiers and operator;
    - federal state, postcode, location;
    - annual emissions `em_2015`, `em_2016`, `em_2017` and their mean `em_mean` (t CO₂/yr);
    - activity category;
    - coordinates: `Coordinates_0`/`_1` in WGS84 lon/lat, `geometry_*` and `x`/`y` in
      EPSG:3857;
    - the DBSCAN cluster label `spatial_cluster_euc` (−1 = not clustered, 1–5 = grid-search
      clusters, 6 = large graph);
    - the plot colour and marker size used in the paper's maps.
- **Selection** (paper Sect. 3.2).
  - Installations whose primary activity is energy production are excluded; no energy
    category occurs in the table.
  - So are installations emitting less than 50,000 t CO₂/yr; the smallest `em_mean` is
    50,042.

## Outline of Germany

`german_borders/` holds one (multi)polygon of Germany in WGS84 (lon/lat), in two formats:
- `german_borders.gpkg`;
- the shapefile in `german_borders/shapefile/`.

`data.load_border()` reads the shapefile without extra dependencies. The maps project it to
EPSG:3857 for drawing.

## Provenance

- **Research datasets.**
  - The datasets were exported from the result files written by the experiment runs of the
    paper. Each `metadata.json` records the source file's name, size and SHA-256.
  - Values, types and the order of nodes and edges are preserved, as are flows and costs.
  - Every stored solution is a spanning tree with consistent flows. Its stored cost equals
    the cost recomputed from its edges.
- **Emitter table.**
  - Emission data: the German Emissions Trading Authority (DEHSt) installation lists, as
    cited in the paper (German Environment Federal Office 2019, *Installations covered by
    ETS Germany in 2018*, Deutsche Emissionshandelsstelle).
  - Coordinates were added by georeferencing (paper Sect. 3.2). The method is not recorded
    with the data.
  - The exclusions, clustering and merging are those described in the paper.
- **Outline of Germany.**
  - Included as used for the paper's maps.
  - The file carries no source statement. Its attribute schema (`GID_0 = "DEU"`,
    `NAME_0 = "Germany"`) is that of GADM level-0 boundaries, which suggests GADM as its
    origin. This origin is inferred from the schema, not documented.
- **Fig. 8** is included as published; see `data/figures/figure_08_original.txt`.
