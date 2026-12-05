# Tests

```bash
uv run pytest                  # standard suite (under a minute)
uv run pytest -m extended      # extended regression (opt-in; a few CPU-minutes, all cores)
uv run ruff check . && uv run ruff format --check .
```

The extended group is deselected by default and is not run in continuous integration. To
write a JSON summary of the extended run:

```bash
NETWORK_DESIGN_EXTENDED_REPORT=extended.json uv run pytest -m extended
```

## What is compared

Results are compared at the level where they are meaningful across platforms:

| Quantity | Requirement |
|---|---|
| topology (undirected edge set) | exactly equal |
| cost | within 1e-12 relative, both of the cost recomputed from the solution and of the stored value |
| flows | within the rounding bound n · 2⁻⁵³ · Σ\|supply\| |
| nodes | same set, positions and supplies as the input |
| solution | a spanning tree whose flows satisfy conservation at every node |
| objective | recomputed independently (`math.hypot` lengths, subtree flows, `math.fsum`) and equal within tolerance |

Edge iteration order and bitwise-equal costs are recorded where useful but not required. They
can differ between platforms (see [algorithms.md](algorithms.md#implementation-details-that-affect-results)).

Three notions of optimality are kept distinct:

1. **Optimal topology.** The solution's edge set equals that of a stored exhaustive optimum.
   This is what "percent optimal" counts.
2. **Optimal objective value.** The solution's cost equals the optimal cost. Different trees
   can share the optimal value; a test shows two mirror-image trees with bitwise-equal cost.
3. **Best known solution.** The solution agrees with the cheapest stored solution among the
   compared algorithms (optimal\*), where no exhaustive optimum exists. This is not a claim of
   optimality.

## Standard suite

| File | Content |
|---|---|
| `test_network.py` | cost model, distances, flows (leaf peeling), complete graph, MST starting tree, label types |
| `test_algorithms.py` | every deterministic algorithm on synthetic instances: valid trees, inputs unmodified, local optimality in its own neighbourhood, HVS never worse than its lower-level heuristic, RET with all nodes equals ET, HVS transfer step, exhaustive enumeration vs. brute force, the optimality notions |
| `test_stochastic.py` | DC, NDC, VSDC, VNS and Tabu: validity, local optimality, seeded reproducibility (`rng`), time budgets with a controlled clock, VNS single-move shakes, Tabu non-improving moves and tabu list, termination |
| `test_regression_fast.py` | seven fixture cases from the published experiments (random 6 and 7 sources, grid clusters 1 and 2): starting trees, reproduced solutions of LS, ET, NET, VSLS, VSET and the exhaustive optimum, optimality status, a last-bit cost difference, platform-dependent edge order |
| `test_hvs_transfer_step.py` | one HVS transfer step in detail: reattachment to the nearest node, the best candidate of the step, the full VSET run |
| `test_instances_and_data.py` | shipped-file checksums, dataset loaders, stored solutions as valid trees with consistent costs, random and grid instance generators against the stored instances (including supplies that differ in the last bit) |
| `test_publication.py` | values of Tables 2–5, percent optimal, the Fig. 13 examples and the Appendix cost range, against the published numbers and the documented differences; figure and table writers |
| `test_cli.py`, `test_examples.py` | command line and example scripts |

**Stochastic algorithms.**
- DC, NDC, VSDC, VNS and Tabu are tested for correctness and invariants only.
- Their published results came from unseeded, time-budgeted runs and cannot be regenerated
  exactly. The tests make no claim of run-by-run agreement with them.

## Extended regression

`test_regression_extended.py` re-runs 9,430 deterministic runs from the stored instances and
compares them with the stored published solutions:

- LS, ET, NET, VSLS and VSET on every instance of `random_7_sources`, `random_8_sources` and
  `grid_cluster_1` (9,330 runs);
- the exhaustive optimum on 50 instances of `random_6_sources`;
- VSET on 50 instances of `grid_cluster_2`.

It uses the comparisons above, plus a check that the starting trees match the stored ones.

On a 16-core machine (CPython 3.12) it takes about 3 minutes, using about 3,000 CPU-seconds.
All 9,430 runs agree in topology and in cost within tolerance.
- All 9,430 costs are bitwise equal to the expected costs recorded in the fixtures.
- 9,419 costs are bitwise equal to the stored values. The other 11 differ from them in the
  last bits only, far inside the tolerance.
