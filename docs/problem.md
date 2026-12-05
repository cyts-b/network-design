# Problem definition and assumptions

## The problem

Given a set of nodes with planar positions and supplies:

- **sources** with positive supply,
- **one sink** whose supply is the negated sum of all source supplies (paper Eq. 1),

find the spanning **tree** on these nodes with minimum total cost

$$ C(T) = \sum_{(i,j)\in T} q_{ij}^{\,0.6}\; l_{ij} $$

where $l_{ij}$ is the Euclidean distance between nodes $i$ and $j$, and $q_{ij}$ is the
flow on the edge (paper Eqs. 2–3).

Constraints and properties:

- There are no Steiner nodes: edges join the given nodes only.
- Flows follow from the topology. In a tree with balanced supplies, $q_{ij}$ is the absolute
  net supply of the subtree on one side of the edge (paper Eqs. 4–5; magnitudes are used).
  Choosing the topology therefore fixes the flows, and the problem is to choose the tree.
- The concave exponent 0.6 models economies of scale: one large pipeline is cheaper than two
  small ones carrying the same total flow. This makes branched, Gilbert–Steiner-like trees
  without Steiner points cheaper than a minimum spanning tree, but the cost is no longer a
  sum of fixed edge weights. Classical minimum-spanning-tree algorithms therefore do not
  solve it.
- There are $n^{n-2}$ labelled trees on $n$ nodes, so exhaustive search is practical only for
  very small networks (the paper uses it up to 9 nodes).

## In the package

| Concept | Function | Notes |
|---|---|---|
| node position, supply | node attributes `pos = (x, y)`, `cap` | `cap > 0` source, `cap < 0` sink |
| edge flow | edge attribute `edge_cap` | set by `calculate_flows` |
| edge length | `distance(a, b)` | `numpy.sqrt` of squared coordinate differences |
| edge cost per unit length | `cost_capacity(q) = q ** 0.6` | `COST_EXPONENT = 0.6` |
| total cost | `network_cost(cost_capacity, tree)` | summed in edge iteration order |
| flows of a tree | `calculate_flows(tree)` | leaf peeling (below) |
| starting solution | `starting_tree(network)` | Euclidean MST of the complete graph, with flows |

Every algorithm has the signature `algorithm(tree, cost_function) -> (tree, cost)`. The cost
function is a parameter, so other exponents or cost laws can be studied. The published results
all use `cost_capacity`.

### Flow computation

`calculate_flows` removes leaves repeatedly. The flow on a leaf's edge is the absolute value
of the leaf's accumulated supply, and that supply is added to the neighbour. It returns a copy
of the tree and does not modify its input.

The input must be a forest; a graph that contains a cycle is not supported. This method follows
Heijnen et al. (2020).

### Starting solution

Every algorithm in the paper starts from the same tree:
1. Build the complete graph with Euclidean edge lengths.
2. Take its minimum spanning tree (Kruskal, `networkx.minimum_spanning_tree`).
3. Compute the flows.

The edges of the input network are ignored.

## Assumptions and modelling choices

- **Coordinates and lengths.**
  - The German instances use EPSG:3857 (Web Mercator) coordinates. Lengths are Euclidean
    distances in this projection, in projected metres.
  - At the latitudes of Germany a projected metre is about 0.6 ground metres, so projected
    lengths are roughly 1.5–1.7 times ground distances.
  - The 50 km buffer of the sink grid (Sect. 3.2) is 50,000 projected metres.
  - Relative comparisons between algorithms on the same instance do not depend on this
    choice. Absolute costs and distances do.
- **Random instances.**
  - Positions are uniform on the unit square.
  - Supplies are $(100\,U)^3$ with $U$ uniform on [0, 1) (Sect. 3.1).
  - Lengths and costs are dimensionless.
- **Supplies of the German instances.** Mean annual emissions 2015–2017 in t CO₂/yr. Emitters
  at identical coordinates are merged into one source with the summed supply.
- **Steady, single-commodity flow.** All flow goes to one sink. There are no capacity limits,
  pressure constraints, terrain or routing costs. Cost is proportional to length × flow^0.6.
- **Floating point.**
  - Costs are sums of floating-point terms in edge iteration order. Two trees with the same
    edge set can therefore differ in cost in the last bits when their edges are listed in
    different orders.
  - All algorithms accept a candidate only if its cost is *strictly* lower, so such
    last-bit differences can occasionally decide between equal-cost alternatives.
