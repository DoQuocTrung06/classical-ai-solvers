import argparse
import sys
from pathlib import Path

from kakuro import KakuroBoard, KakuroCSP, KakuroSolver, SolverConfig
from kakuro.inference import INFERENCES
from kakuro.solver import VALUE_ORDERS, VARIABLE_ORDERS

HERE = Path(__file__).resolve().parent
PUZZLE_DIR = HERE / "puzzles"


def default_puzzles():
    return sorted(PUZZLE_DIR.glob("*.txt"))


def resolve_puzzle(name):
    path = Path(name)
    if path.exists():
        return path
    candidate = PUZZLE_DIR / name
    if candidate.exists():
        return candidate
    candidate = PUZZLE_DIR / f"{name}.txt"
    if candidate.exists():
        return candidate
    raise SystemExit(f"puzzle not found: {name}")


def command_solve(args):
    config = SolverConfig(args.inference, args.var, args.value,
                          combo_domains=not args.no_combo, preprocess=not args.no_preprocess)
    paths = [resolve_puzzle(p) for p in args.puzzles] or default_puzzles()
    for path in paths:
        board = KakuroBoard.from_file(path)
        csp = KakuroCSP(board)
        solver = KakuroSolver(csp, config, time_limit=args.time_limit)
        solution = solver.solve()
        stats = solver.stats
        print(f"== {board.name}: {len(csp.variables)} variables, {len(csp.constraints)} runs")
        print(f"   config      : {config.label}")
        if solution is None:
            reason = "search limit reached" if stats.limit_reached else "no solution"
            print(f"   result      : {reason}")
        else:
            print(board.to_text(solution))
            print(f"   verified    : {csp.is_solution(solution)}")
        print(f"   time        : {stats.time_ms:.2f} ms")
        print(f"   assignments : {stats.nodes}   backtracks: {stats.backtracks}   "
              f"max depth: {stats.max_depth}")
        print(f"   revisions   : {stats.revisions}   pruned values: {stats.pruned_values}")
        if args.unique:
            count = KakuroSolver(csp, config, time_limit=args.time_limit).count_solutions(2)
            print(f"   unique      : {count == 1}")
        print()


def command_ui(args):
    from kakuro.visualizer import launch

    paths = [resolve_puzzle(p) for p in args.puzzles] or default_puzzles()
    launch(paths, preset=args.preset)


def command_benchmark(args):
    from benchmark import run_benchmark

    paths = [resolve_puzzle(p) for p in args.puzzles] or default_puzzles()
    run_benchmark(paths, repeats=args.repeats, time_limit=args.time_limit,
                  output_dir=Path(args.output))


def command_stability(args):
    from stability import run_stability

    paths = [resolve_puzzle(p) for p in args.puzzles] or default_puzzles()
    run_stability(paths, runs=args.runs, time_limit=args.time_limit, output_dir=Path(args.output))


def build_parser():
    parser = argparse.ArgumentParser(description="Kakuro CSP solver and visualizer")
    sub = parser.add_subparsers(dest="command", required=True)

    solve = sub.add_parser("solve", help="solve puzzles in the terminal")
    solve.add_argument("puzzles", nargs="*", help="puzzle file or name in puzzles/")
    solve.add_argument("--inference", choices=sorted(INFERENCES), default="ac3")
    solve.add_argument("--var", choices=VARIABLE_ORDERS, default="mrv-degree")
    solve.add_argument("--value", choices=VALUE_ORDERS, default="lcv")
    solve.add_argument("--no-combo", action="store_true",
                       help="start from domains 1..9 instead of sum combinations")
    solve.add_argument("--no-preprocess", action="store_true",
                       help="skip the AC-3 pass that runs before search")
    solve.add_argument("--unique", action="store_true", help="also check the solution is unique")
    solve.add_argument("--time-limit", type=float, default=60.0)
    solve.set_defaults(func=command_solve)

    ui = sub.add_parser("ui", help="open the step-by-step visualizer")
    ui.add_argument("puzzles", nargs="*")
    ui.add_argument("--preset", type=int, default=0, help="0 = full solver, 3 = plain backtracking")
    ui.set_defaults(func=command_ui)

    bench = sub.add_parser("benchmark", help="compare solver configurations")
    bench.add_argument("puzzles", nargs="*")
    bench.add_argument("--repeats", type=int, default=5)
    bench.add_argument("--time-limit", type=float, default=30.0)
    bench.add_argument("--output", default=str(HERE / "results"))
    bench.set_defaults(func=command_benchmark)

    stability = sub.add_parser("stability", help="repeat every configuration with shuffled variable orders")
    stability.add_argument("puzzles", nargs="*")
    stability.add_argument("--runs", type=int, default=20)
    stability.add_argument("--time-limit", type=float, default=2.0)
    stability.add_argument("--output", default=str(HERE / "results"))
    stability.set_defaults(func=command_stability)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    sys.exit(main())
