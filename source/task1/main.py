from __future__ import annotations

import argparse
import random
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING or __package__:
    from .base_solver import BaseNQueenSolver, SolveResult
    from .min_conflicts_solver import (
        HeuristicMinConflictsSolver,
        MinConflictsSolveResult,
        MinConflictsSolver,
    )
    from .sat_solver import PySATNQueenSolver, SATSolveResult
else:
    from base_solver import BaseNQueenSolver, SolveResult
    from min_conflicts_solver import (
        HeuristicMinConflictsSolver,
        MinConflictsSolveResult,
        MinConflictsSolver,
    )
    from sat_solver import PySATNQueenSolver, SATSolveResult


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run N-Queen solvers (PySAT Glucose3 and Min-Conflicts)."
    )
    parser.add_argument(
        "--n",
        type=int,
        default=8,
        help="Board size N >= 1 (default: 8).",
    )
    parser.add_argument(
        "--solver",
        choices=("all", "sat", "mc", "heuristic"),
        default="all",
        help="Solver selection (default: all).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for Min-Conflicts solvers (default: 42).",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=None,
        help="Maximum steps for Min-Conflicts (default: max(2000, 20 * N)).",
    )
    parser.add_argument(
        "--no-board",
        action="store_true",
        help="Suppress chessboard rendering in output.",
    )
    return parser


def _format_metric(result: SolveResult) -> str:
    if isinstance(result, SATSolveResult):
        return f"clauses={result.num_clauses}"
    if isinstance(result, MinConflictsSolveResult):
        return f"steps={result.steps}/{result.max_steps}"
    return "-"


def _create_solvers(
    args: argparse.Namespace,
    shared_init: Optional[list[int]],
) -> list[BaseNQueenSolver]:
    solvers: list[BaseNQueenSolver] = []

    if args.solver in ("all", "sat"):
        if args.solver == "all" and args.n > 60:
            print(
                "Skipped PySAT (Glucose3) for N > 60 due to O(N^3) clause growth; "
                "pass --solver sat to force."
            )
        else:
            solvers.append(PySATNQueenSolver(args.n))

    if args.solver in ("all", "mc"):
        solvers.append(
            MinConflictsSolver(
                args.n,
                max_steps=args.max_steps,
                seed=args.seed,
                initial_state=shared_init,
            )
        )

    if args.solver in ("all", "heuristic"):
        solvers.append(
            HeuristicMinConflictsSolver(
                args.n,
                max_steps=args.max_steps,
                seed=args.seed,
                initial_state=shared_init,
            )
        )

    return solvers


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.n < 1:
        parser.error("--n must be an integer >= 1.")
    if args.max_steps is not None and args.max_steps < 0:
        parser.error("--max-steps must be an integer >= 0.")

    shared_init = [random.Random(args.seed).randrange(args.n) for _ in range(args.n)]
    solvers = _create_solvers(args, shared_init)

    results: list[SolveResult] = [solver.solve() for solver in solvers]

    print(f"N-Queen Solver Demo (N={args.n}, seed={args.seed})")
    header = (
        f"{'Solver':<42} {'Solved':<8} {'Metric':<20} "
        f"{'Solve (ms)':>11} {'Total (ms)':>11} {'Valid':<6}"
    )
    print(header)
    print("-" * len(header))

    first_solved: Optional[SolveResult] = None
    for res in results:
        valid_str = str(res.board.is_valid()) if res.board is not None else "N/A"
        print(
            f"{res.solver_name:<42} {str(res.solved):<8} {_format_metric(res):<20} "
            f"{res.solve_time * 1000:>11.4f} {res.total_time * 1000:>11.4f} {valid_str:<6}"
        )
        if first_solved is None and res.solved and res.board is not None:
            first_solved = res

    if not args.no_board:
        print()
        if first_solved is not None and first_solved.board is not None:
            print(f"Solution ({first_solved.solver_name}):")
            print(first_solved.board.render(max_display=20))
        else:
            print("No valid solution found.")


if __name__ == "__main__":
    main()
