"""Command-line interface: ``network-design``.

Examples::

    network-design datasets
    network-design solve random_7_sources 3 VSET
    network-design table 4 --output results/
    network-design figure 12 --output results/
    network-design all --output results/
"""

import argparse
import importlib.util
import sys
from pathlib import Path

from . import __version__


def _cmd_datasets(args):
    from . import data

    for ds in data.list_datasets():
        meta = data.metadata(ds)
        print(f"{ds:30s} {len(data.instance_ids(ds)):6d} instances  {meta.get('description', '')}")


def _cmd_algorithms(args):
    from .algorithms import ALGORITHMS

    for a in ALGORITHMS.values():
        flags = ", ".join(
            f for f, on in (("stochastic", a.stochastic), ("time budget", a.time_budgeted)) if on
        )
        print(f"{a.abbreviation:9s} {a.key:15s} {a.name}" + (f"  [{flags}]" if flags else ""))


def _cmd_solve(args):
    from . import data
    from .algorithms import get_algorithm
    from .network import cost_capacity, network_cost, run_timed, starting_tree

    try:
        algorithm = get_algorithm(args.algorithm)
    except KeyError as exc:
        raise SystemExit(exc.args[0]) from None
    tree = starting_tree(data.load_network(args.dataset, args.instance))
    solution, cost, seconds = run_timed(tree, cost_capacity, algorithm.function)
    print(f"{args.dataset} instance {args.instance}, {algorithm.abbreviation} ({algorithm.name})")
    print(f"  starting tree (MST) cost: {float(network_cost(cost_capacity, tree)):.10g}")
    print(f"  solution cost:            {float(cost):.10g}   ({seconds:.2f} s)")
    try:
        stored = data.stored_cost(args.dataset, args.instance, algorithm.key)
        same = {frozenset(e) for e in solution.edges} == {
            frozenset(e)
            for e in data.load_stored_solution(args.dataset, args.instance, algorithm.key).edges
        }
        print(f"  stored cost (published run): {stored:.10g}")
        print(f"  same topology as stored:     {'yes' if same else 'no'}")
    except KeyError:
        pass
    if args.edges:
        for u, v, q in solution.edges(data="edge_cap"):
            print(f"  {u} -- {v}  flow {q:.6g}")


def _figures(numbers, output):
    if importlib.util.find_spec("matplotlib") is None:
        raise SystemExit(
            "figures need matplotlib: install the 'plot' extra, "
            "e.g. pip install 'network-design[plot]' or uv sync --extra plot"
        )
    from .publication.figures import FIGURES

    paths = []
    for n in numbers:
        if n not in FIGURES:
            raise SystemExit(f"figure {n} is not available; choose from {sorted(FIGURES)}")
        paths += FIGURES[n](output)
    return paths


def _cmd_figure(args):
    for p in _figures(args.numbers, args.output):
        print(p)


def _cmd_table(args):
    from .publication.tables import EXTRAS, TABLES

    for key in args.numbers:
        fn = TABLES.get(int(key)) if key.isdigit() else EXTRAS.get(key)
        if fn is None:
            raise SystemExit(
                f"table {key} is not available; choose from {sorted(TABLES)} or {sorted(EXTRAS)}"
            )
        for p in fn(args.output):
            print(p)


def _cmd_all(args):
    from .publication.figures import FIGURES
    from .publication.tables import EXTRAS, TABLES

    out = Path(args.output)
    for fn in [*TABLES.values(), *EXTRAS.values()]:
        for p in fn(out / "tables"):
            print(p)
    for p in _figures(sorted(FIGURES), out / "figures"):
        print(p)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="network-design",
        description="Minimum-cost pipeline network design (Yeates et al. 2021): algorithms, "
        "research data and the paper's figures and tables.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("datasets", help="list the research datasets")
    p.set_defaults(func=_cmd_datasets)

    p = sub.add_parser("algorithms", help="list the algorithms")
    p.set_defaults(func=_cmd_algorithms)

    p = sub.add_parser("solve", help="run one algorithm on one stored instance from its MST")
    p.add_argument("dataset", help="dataset name, e.g. random_7_sources")
    p.add_argument("instance", type=int, help="instance id")
    p.add_argument("algorithm", help="abbreviation (LS, ET, VSET, ...) or dataset key")
    p.add_argument("--edges", action="store_true", help="print the edges and flows of the solution")
    p.set_defaults(func=_cmd_solve)

    p = sub.add_parser("figure", help="draw figures of the paper from the stored results")
    p.add_argument("numbers", nargs="+", type=int, help="figure numbers (8-21)")
    p.add_argument("--output", "-o", default="publication-output/figures", help="output directory")
    p.set_defaults(func=_cmd_figure)

    p = sub.add_parser("table", help="write tables of the paper from the stored results")
    p.add_argument(
        "numbers", nargs="+", help="table numbers (2-5), 'sink-range' or 'fig13-metrics'"
    )
    p.add_argument("--output", "-o", default="publication-output/tables", help="output directory")
    p.set_defaults(func=_cmd_table)

    p = sub.add_parser("all", help="write every supported figure and table")
    p.add_argument("--output", "-o", default="publication-output", help="output directory")
    p.set_defaults(func=_cmd_all)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
