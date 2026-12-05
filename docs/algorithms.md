# Algorithms

Every algorithm takes a spanning tree with flows and a cost function and returns
`(tree, cost)`. The input tree is never modified. In the paper every run starts from the
Euclidean minimum spanning tree (`starting_tree`) and uses `cost_capacity` (flow^0.6 × length).

| Abbr. | Name | Function | Dataset key | Stochastic | Time budget |
|---|---|---|---|---|---|
| LS | Local Search | `local_search` | `local` | | |
| DC | Delta Change | `delta_change` | `delta` | yes | |
| NDC | Nested Delta Change | `delta_change_recursive` | `delta2` | yes | |
| ET | Edge Turn | `edge_turn` | `edge` | | |
| NET | Nested Edge Turn | `edge_turn_recursive` | `edge2` | | |
| RET-ne | Reduced Edge Turn | `edge_turn_closest(…, ne)` | `edge_<ne>` | | |
| VNS | Variable Neighbourhood Search | `vns` | `vns` | yes | yes |
| Tabu | Tabu Search | `tabu` | `tabu` | | yes |
| VSLS | High Valency Shuffle + LS | `high_valency_shuffle_local_search` | `shuffle_local` | | |
| VSDC | High Valency Shuffle + DC | `high_valency_shuffle_delta_change` | `shuffle_del` | yes | |
| VSET | High Valency Shuffle + ET | `high_valency_shuffle_edge_turn` | `shuffle_edge` | | |
| VSRET-ne | High Valency Shuffle + RET-ne | `high_valency_shuffle_edge_turn_closest(…, ne)` | `meta_edge_<ne>` | | |
| optimal | exhaustive enumeration | `optimal_from_prufer_sequence` | `opt` | | |

`network_design.ALGORITHMS` maps the dataset keys to these functions, with abbreviation, name
and flags. `get_algorithm("VSET")` accepts either form. The dataset key `meta_edge_full` (Fig. 16) is VSET run on the
reduced Edge Turn instances.

Tabu Search draws no random numbers. It is listed with a time budget because its result
depends on how many iterations fit into the budget.

## Neighbourhoods and acceptance

- **Cycle move** (LS, DC, NDC, VNS, Tabu).
  1. Add an edge of the complete graph between a node and a non-neighbour, which closes a
     cycle.
  2. Remove one of the other edges of the cycle.
- **Edge-turn move** (ET, NET, RET).
  1. Remove one tree edge, which splits the tree into two components.
  2. Reconnect the components by joining an end of the removed edge in one component to a
     node of the other component.
- **Acceptance.**
  - A candidate is accepted only if its recomputed cost is strictly lower than the
    incumbent's. Tabu Search is the exception (below).
  - *Steepest descent* (LS, ET, NET, RET) collects all improving candidates of a pass and
    moves to the cheapest. On ties, the candidate found first wins.
  - *First descent* (DC, NDC) moves to the first improving candidate and restarts the pass.
- **Termination.** Every descent method stops when a full pass finds no improvement, i.e. at a
  local minimum of its neighbourhood.

## The algorithms

**Local Search (LS).**
- Steepest descent over cycle moves.
- Every node `i` (in node order) is joined to every non-adjacent node `j` (in node order).
  Each other edge of the cycle is then removed in turn.
- After Brimberg et al. (2003).

**Delta Change (DC).**
- First descent over cycle moves.
- The node order is shuffled once per call (`random.shuffle`), and every pass follows that
  order.
- All non-adjacent nodes are considered as partners. The search is not restricted to the
  closest nodes.
- After Rothfarb et al. (1970), with the randomised order of André et al. (2013).

**Nested Delta Change (NDC).**
- Delta Change with nested searches. For every non-improving candidate, a nested
  first-descent pass of depth `recursion_level - 1` runs from that candidate.
- An improving nested result is accepted like a direct improvement, so one step can move two
  cycle moves away.
- Nested passes use the unshuffled node order.
- The paper uses `recursion_level = 2`.

**Edge Turn (ET).**
- Steepest descent over edge-turn moves.
- Tree edges are removed in edge iteration order. Every reconnection through the removed
  edge's ends is tried.
- After Heijnen et al. (2020).

**Nested Edge Turn (NET).**
- Edge Turn in which a nested edge-turn pass of depth `recursion_level - 1` also runs from
  every candidate.
- Improving nested results join the outer candidate list.
- The paper uses `recursion_level = 2`.

**Reduced Edge Turn (RET-ne, Sect. 4.3).**
- Edge Turn in which a component is reconnected only through its `ne` nodes closest to the
  removed edge's other end.
- The paper uses ne = 3, 5, 7, 9, 12 and 15.

**Variable Neighbourhood Search (VNS).**
1. Local Search from the input gives the incumbent. Its wall-clock time `t_LS` sets the budget
   `10 × t_LS`.
2. Until the budget is spent, repeat:
   - *Shake.* Join a random node to a random non-adjacent node, and keep the cheapest tree
     obtained by removing another edge of the cycle.
   - *Descend.* Run Local Search from the shaken tree.
   - *Accept.* The result replaces the incumbent if it is strictly cheaper.

The neighbourhood index is reset to k = 1 before every shake and is never increased, so every
shake is a single cycle move. A maximum of `k_max = 5` is declared but never reached. The
paper's description (Sect. 2.3.3, Fig. 5) has the search radius increase progressively. The
published VNS results come from this k = 1 behaviour, which the package reproduces.
After Brimberg et al. (2003).

**Tabu Search.**
1. Local Search from the input gives the incumbent and the budget `10 × t_LS`.
2. Until the budget is spent, repeat:
   - Evaluate every cycle move of the current solution, except tabu moves.
   - Move to the cheapest candidate, even if it is more expensive than the current solution.
   - Record the move (added edge, removed edge) at the front of the tabu list. The list holds
     the last 7 moves, and a move is tabu in either direction.
3. Return the cheapest solution visited.

On very small networks (three nodes) every move can become tabu; the search then stops with a
`RuntimeError`.

**Exhaustive optimum.**
- Every Prüfer sequence is decoded to a tree, in lexicographic order of `itertools.product`.
- The first tree of strictly lowest cost is kept.
- There are n^(n−2) trees: 16,807 for 7 nodes and 4,782,969 for 9 nodes.

## High Valency Shuffle (HVS)

HVS is the metaheuristic introduced in the paper (Table 1). It addresses a characteristic
weakness of local search on this problem.

- **The weakness.** Good trees often route flow through *high-valency nodes* (degree > 2),
  where several branches merge. A single cycle or edge-turn move can change only one edge.
  Moving a junction from one node to a nearby node needs several coordinated edge changes
  at once, so local search gets stuck.
- **What HVS adds.** It transfers *all* edges of a high-valency node to a nearby node in one
  move, then lets a lower-level heuristic (LS, DC, ET or RET) repair and improve the result.

**Steps.**

1. Run the lower-level heuristic `h` from the starting tree; the result is the incumbent.
2. For every high-valency node `v` of the incumbent (degree > 2, in node order), and for each
   of the 4 nodes nearest to `v` (Euclidean, nearest first) as target `c`:
   1. **Transfer.** Replace every edge `(v, x)` with `x ≠ c` by `(c, x)`.
   2. **Reattach.**
      - If `c` was a neighbour of `v`, the edge `(v, c)` remains and `v` stays connected.
      - Otherwise `v` is left without edges and is reattached to **its nearest node**, the
        first of the 4 candidates.
   3. **Repair.**
      - The transfer may close one cycle. If it does, each edge of that cycle is removed in
        turn, giving one tree per removed edge.
      - Otherwise the transferred graph is already a tree.
   4. **Improve.** Run `h` on every resulting tree.
3. If the cheapest tree from step 2 is strictly cheaper than the incumbent, it becomes the
   incumbent and step 2 is repeated. Otherwise the incumbent is returned.

`high_valency_transfer(graph, node, target, nearest)` performs steps 2.1–2.2 alone. It is
useful for following one move.

**Reattachment rule.**
- Table 1 of the paper (Step 3b) reads "Connect nHV to nC if not already done", i.e. it
  reattaches the isolated node to the target `c`. The published runs reattach it to its
  nearest node instead.
- The two rules give the same intermediate graph whenever `c` is the nearest node or was
  already adjacent to `v`. Otherwise they give different intermediate graphs, from which
  the lower-level heuristic then continues.
- All published HVS results (VSLS, VSDC, VSET, VSRET) use the nearest-node rule, and so does
  this package.

**Variants.**
- VSLS (`h` = LS), VSDC (`h` = DC), VSET (`h` = ET) and VSRET-ne (`h` = RET-ne).
- `high_valency_shuffle(tree, cost_function, heuristic)` accepts any function with the
  heuristic signature.

## Implementation details that affect results

The details below are part of the algorithms as published and are reproduced unchanged.

- **Cost model.** Cost exponent 0.6. Euclidean lengths in the instance's coordinates; for the
  German instances these are EPSG:3857 projected metres ([problem.md](problem.md)).
- **Starting tree.** Every algorithm starts from the Euclidean minimum spanning tree of the
  complete graph (Kruskal), not from a tree built with the concave cost.
- **Iteration and tie-breaking order.** Node order, neighbour order, and the edge iteration
  order of networkx graphs determine which of several equal-cost candidates is kept. Graphs
  are copied with `Graph.copy`, which preserves these orders.
- **Time budgets (VNS, Tabu).**
  - Both stop after 10 × the wall-clock time of an initial Local Search on the same input.
  - The number of iterations, and therefore the result, depends on machine speed and load.
  - The published runs ran several instances in parallel worker processes.
- **Randomness (DC, NDC, VSDC, VNS).**
  - By default these algorithms draw from Python's global `random` module, unseeded.
  - The published runs did not record seeds, so their exact stochastic results cannot be
    regenerated.
  - For controlled experiments, pass `rng=random.Random(seed)`. VNS is still
    time-budgeted, so even seeded VNS runs depend on timing.
- **DC partners.** Not restricted to the closest nodes (cf. Sect. 2.3.1).
- **VNS neighbourhood.** k = 1 only (above).
- **HVS reattachment.** Nearest node (above). There are 4 transfer targets per high-valency
  node.
- **Floating point.**
  - Costs are summed in edge iteration order.
  - Two runs can produce the same tree with edges in a different order, and then with costs
    that differ in the last bits. This happens across platforms, or with a different
    accepted move that has equal cost up to rounding.
  - Topologies, and costs to about 1e-15 relative, are the meaningful quantities.
    [testing.md](testing.md) describes what the tests compare.

## Complexity and run times

The paper estimates empirical time complexity by fitting `t = A·n^B` to the mean stored run
times on the random sets with 5–28 sources (Table 4, Fig. 14).

| | ET | DC | LS | VNS | VSET | Tabu | VSDC | VSLS | NDC | NET |
|---|---|---|---|---|---|---|---|---|---|---|
| B (recomputed fit) | 3.80 | 4.32 | 4.18 | 4.48 | 4.39 | 4.52 | 4.60 | 5.22 | 5.61 | 5.69 |
| mean time, 28 sources (stored, s) | 23 | 65 | 104 | 1326 | 533 | 1284 | 1673 | 2942 | 5092 | 11050 |

These times are wall-clock times of the published runs on the authors' hardware, with
several runs in parallel. Absolute times on other machines will differ; the ratios between
algorithms are more transferable.

Further run-time notes:
- **Cluster 6.** On the 95-node network the published run times range from 0.3 h (ET) to
  about 25 h (VSET, VNS, Tabu); see Table 5.
- **Exhaustive optimum.** This takes about 2 s for 7 nodes (16,807 trees) on a current
  laptop and grows as n^(n−2).

**Practical guidance.**
- **ET** is the fastest method, but it is often trapped in local minima.
- **VSET** was the fastest HVS variant in the paper's experiments, with optimal* rates
  close to those of VSLS and VSDC; on cluster 5 they were 90.8% and 96.9% (Figs. 9–12).
- **VSRET-12** (`meta_edge_12`) kept 100% optimal* on the 28-source study at about half of
  VSET's time (Fig. 16).
