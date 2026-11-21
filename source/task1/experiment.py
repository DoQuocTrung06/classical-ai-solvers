from __future__ import annotations

import argparse
import csv
from pathlib import Path
import random
from typing import TYPE_CHECKING

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

if TYPE_CHECKING or __package__:
    from .min_conflicts_solver import HeuristicMinConflictsSolver, MinConflictsSolver
    from .sat_solver import CNFEncoder, PySATNQueenSolver
else:
    from min_conflicts_solver import HeuristicMinConflictsSolver, MinConflictsSolver
    from sat_solver import CNFEncoder, PySATNQueenSolver

RESULTS_DIR: Path = Path(__file__).resolve().parent / "results"
SAT_N_VALUES: tuple[int, ...] = (4, 8, 12, 16, 20, 25, 30, 35, 40, 45, 50)
MC_N_VALUES: tuple[int, ...] = (8, 16, 32, 64, 100, 200, 500)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run Task 1 benchmarks and export CSV tables and 300 DPI plots."
    )
    parser.add_argument(
        "--sat-only",
        action="store_true",
        help="Run only the PySAT (Glucose3) benchmark.",
    )
    parser.add_argument(
        "--mc-only",
        action="store_true",
        help="Run only the Min-Conflicts comparison benchmark.",
    )
    parser.add_argument(
        "--sat-repeats",
        type=int,
        default=5,
        help="Number of repetitions per N for PySAT benchmark (default: 5).",
    )
    parser.add_argument(
        "--mc-runs",
        type=int,
        default=40,
        help="Number of paired random trials per N for Min-Conflicts (default: 40).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Base random seed for Min-Conflicts benchmark (default: 42).",
    )
    return parser


def run_sat_benchmark(repeats: int, results_dir: Path) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    csv_path = results_dir / "sat_benchmark.csv"
    png_path = results_dir / "sat_benchmark.png"

    rows: list[dict[str, object]] = []
    n_list: list[int] = []
    clauses_list: list[int] = []
    enc_means: list[float] = []
    solve_means: list[float] = []
    total_means: list[float] = []

    print("Benchmark 1.2: PySAT (Glucose3)")
    header = (
        f"{'N':>4} {'Vars':>6} {'Clauses':>10} {'Expected':>10} "
        f"{'Enc (ms)':>11} {'Solve (ms)':>11} {'Total (ms)':>11}"
    )
    print(header)
    print("-" * len(header))

    for n in SAT_N_VALUES:
        enc_times_ms: list[float] = []
        solve_times_ms: list[float] = []
        total_times_ms: list[float] = []
        solved_runs = 0
        num_vars = n * n
        num_clauses = 0
        expected_clauses = CNFEncoder.expected_clause_count(n)

        for _ in range(repeats):
            result = PySATNQueenSolver(n).solve()
            if result.solved:
                solved_runs += 1
            num_vars = result.num_variables
            num_clauses = result.num_clauses
            enc_times_ms.append(result.encode_time * 1000.0)
            solve_times_ms.append(result.solve_time * 1000.0)
            total_times_ms.append(result.total_time * 1000.0)

        avg_enc = float(np.mean(enc_times_ms))
        std_enc = float(np.std(enc_times_ms))
        avg_solve = float(np.mean(solve_times_ms))
        std_solve = float(np.std(solve_times_ms))
        avg_total = float(np.mean(total_times_ms))
        std_total = float(np.std(total_times_ms))

        n_list.append(n)
        clauses_list.append(num_clauses)
        enc_means.append(avg_enc)
        solve_means.append(avg_solve)
        total_means.append(avg_total)

        rows.append(
            {
                "n": n,
                "num_variables": num_vars,
                "num_clauses": num_clauses,
                "expected_clauses": expected_clauses,
                "solved_runs": solved_runs,
                "total_runs": repeats,
                "avg_encode_ms": f"{avg_enc:.4f}",
                "std_encode_ms": f"{std_enc:.4f}",
                "avg_solve_ms": f"{avg_solve:.4f}",
                "std_solve_ms": f"{std_solve:.4f}",
                "avg_total_ms": f"{avg_total:.4f}",
                "std_total_ms": f"{std_total:.4f}",
            }
        )
        print(
            f"{n:>4} {num_vars:>6} {num_clauses:>10} {expected_clauses:>10} "
            f"{avg_enc:>11.4f} {avg_solve:>11.4f} {avg_total:>11.4f}"
        )

    fieldnames = [
        "n",
        "num_variables",
        "num_clauses",
        "expected_clauses",
        "solved_runs",
        "total_runs",
        "avg_encode_ms",
        "std_encode_ms",
        "avg_solve_ms",
        "std_solve_ms",
        "avg_total_ms",
        "std_total_ms",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.0, 4.2), facecolor="white")

    ax1.plot(n_list, clauses_list, color="#1f4e79", marker="o", linewidth=1.8, markersize=5)
    ax1.set_title("CNF Clauses vs Board Size N")
    ax1.set_xlabel("Board Size (N)")
    ax1.set_ylabel("Total CNF Clauses")
    ax1.grid(True, linestyle="--", linewidth=0.5, alpha=0.6)

    ax2.plot(
        n_list,
        enc_means,
        color="#4d4d4d",
        marker="^",
        linestyle="--",
        linewidth=1.5,
        markersize=4.5,
        label="Encode Time",
    )
    ax2.plot(
        n_list,
        solve_means,
        color="#1f4e79",
        marker="o",
        linewidth=1.8,
        markersize=5,
        label="Glucose3 Solve Time",
    )
    ax2.plot(
        n_list,
        total_means,
        color="#b22222",
        marker="s",
        linewidth=1.6,
        markersize=4.5,
        label="Total Time",
    )
    ax2.set_title("PySAT (Glucose3) Runtime vs Board Size N")
    ax2.set_xlabel("Board Size (N)")
    ax2.set_ylabel("Mean Time (ms)")
    ax2.grid(True, linestyle="--", linewidth=0.5, alpha=0.6)
    ax2.legend(frameon=True, fontsize=8.5)

    fig.tight_layout()
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {csv_path}")
    print(f"Saved: {png_path}\n")
    return csv_path


def run_min_conflicts_benchmark(
    runs: int, base_seed: int, results_dir: Path
) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    csv_path = results_dir / "min_conflicts_benchmark.csv"
    png_path = results_dir / "min_conflicts_benchmark.png"

    rows: list[dict[str, object]] = []
    n_list: list[int] = []
    std_steps_means: list[float] = []
    heu_steps_means: list[float] = []
    std_times_means: list[float] = []
    heu_times_means: list[float] = []

    print("Benchmark 1.3: Standard Min-Conflicts vs Heuristic LMMC")
    header = (
        f"{'N':>4} {'Std OK%':>8} {'Heu OK%':>8} {'Std Steps':>11} "
        f"{'Heu Steps':>11} {'Red%':>7} {'Std (ms)':>10} {'Heu (ms)':>10}"
    )
    print(header)
    print("-" * len(header))

    for n in MC_N_VALUES:
        std_steps: list[int] = []
        heu_steps: list[int] = []
        std_solved_steps: list[int] = []
        heu_solved_steps: list[int] = []
        std_times_ms: list[float] = []
        heu_times_ms: list[float] = []

        for run_idx in range(runs):
            init_rng = random.Random(base_seed + n * 1000 + run_idx)
            init_state = [init_rng.randrange(n) for _ in range(n)]
            run_seed = base_seed + n * 10000 + run_idx

            std_res = MinConflictsSolver(
                n, seed=run_seed, initial_state=init_state
            ).solve()
            heu_res = HeuristicMinConflictsSolver(
                n, seed=run_seed, initial_state=init_state
            ).solve()

            std_steps.append(std_res.steps)
            heu_steps.append(heu_res.steps)
            if std_res.solved:
                std_solved_steps.append(std_res.steps)
            if heu_res.solved:
                heu_solved_steps.append(heu_res.steps)
            std_times_ms.append(std_res.solve_time * 1000.0)
            heu_times_ms.append(heu_res.solve_time * 1000.0)

        std_success_rate = 100.0 * len(std_solved_steps) / runs
        heu_success_rate = 100.0 * len(heu_solved_steps) / runs
        std_avg_steps = float(np.mean(std_steps))
        std_std_steps = float(np.std(std_steps))
        heu_avg_steps = float(np.mean(heu_steps))
        heu_std_steps = float(np.std(heu_steps))

        std_solved_str = (
            f"{float(np.mean(std_solved_steps)):.2f}" if std_solved_steps else ""
        )
        heu_solved_str = (
            f"{float(np.mean(heu_solved_steps)):.2f}" if heu_solved_steps else ""
        )
        step_reduction_pct = (
            (std_avg_steps - heu_avg_steps) / std_avg_steps * 100.0
            if std_avg_steps > 0.0
            else 0.0
        )
        std_avg_time_ms = float(np.mean(std_times_ms))
        heu_avg_time_ms = float(np.mean(heu_times_ms))

        n_list.append(n)
        std_steps_means.append(std_avg_steps)
        heu_steps_means.append(heu_avg_steps)
        std_times_means.append(std_avg_time_ms)
        heu_times_means.append(heu_avg_time_ms)

        rows.append(
            {
                "n": n,
                "runs": runs,
                "std_success_rate": f"{std_success_rate:.2f}",
                "heu_success_rate": f"{heu_success_rate:.2f}",
                "std_avg_steps": f"{std_avg_steps:.2f}",
                "std_std_steps": f"{std_std_steps:.2f}",
                "std_solved_avg_steps": std_solved_str,
                "heu_avg_steps": f"{heu_avg_steps:.2f}",
                "heu_std_steps": f"{heu_std_steps:.2f}",
                "heu_solved_avg_steps": heu_solved_str,
                "step_reduction_pct": f"{step_reduction_pct:.2f}",
                "std_avg_time_ms": f"{std_avg_time_ms:.4f}",
                "heu_avg_time_ms": f"{heu_avg_time_ms:.4f}",
            }
        )
        print(
            f"{n:>4} {std_success_rate:>7.1f}% {heu_success_rate:>7.1f}% "
            f"{std_avg_steps:>11.2f} {heu_avg_steps:>11.2f} "
            f"{step_reduction_pct:>6.1f}% {std_avg_time_ms:>10.4f} {heu_avg_time_ms:>10.4f}"
        )

    fieldnames = [
        "n",
        "runs",
        "std_success_rate",
        "heu_success_rate",
        "std_avg_steps",
        "std_std_steps",
        "std_solved_avg_steps",
        "heu_avg_steps",
        "heu_std_steps",
        "heu_solved_avg_steps",
        "step_reduction_pct",
        "std_avg_time_ms",
        "heu_avg_time_ms",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.0, 4.2), facecolor="white")
    positions = np.arange(len(n_list))
    width = 0.36
    labels = [str(n) for n in n_list]

    ax1.bar(
        positions - width / 2,
        std_steps_means,
        width=width,
        color="#4d4d4d",
        label="Standard Min-Conflicts",
    )
    ax1.bar(
        positions + width / 2,
        heu_steps_means,
        width=width,
        color="#1f4e79",
        label="Heuristic (LMMC)",
    )
    ax1.set_title("Average Steps by Board Size N")
    ax1.set_xlabel("Board Size (N)")
    ax1.set_ylabel("Average Steps")
    ax1.set_xticks(positions)
    ax1.set_xticklabels(labels)
    ax1.grid(True, axis="y", linestyle="--", linewidth=0.5, alpha=0.6)
    ax1.legend(frameon=True, fontsize=8.5)

    ax2.plot(
        positions,
        std_times_means,
        color="#4d4d4d",
        marker="s",
        linestyle="--",
        linewidth=1.6,
        markersize=5,
        label="Standard Min-Conflicts",
    )
    ax2.plot(
        positions,
        heu_times_means,
        color="#b22222",
        marker="o",
        linewidth=1.8,
        markersize=5,
        label="Heuristic (LMMC)",
    )
    ax2.set_title("Average Solve Time by Board Size N")
    ax2.set_xlabel("Board Size (N)")
    ax2.set_ylabel("Mean Solve Time (ms)")
    ax2.set_xticks(positions)
    ax2.set_xticklabels(labels)
    ax2.grid(True, linestyle="--", linewidth=0.5, alpha=0.6)
    ax2.legend(frameon=True, fontsize=8.5)

    fig.tight_layout()
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {csv_path}")
    print(f"Saved: {png_path}\n")
    return csv_path


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.sat_only and args.mc_only:
        parser.error("Cannot specify both --sat-only and --mc-only.")
    if args.sat_repeats < 1:
        parser.error("--sat-repeats must be an integer >= 1.")
    if args.mc_runs < 1:
        parser.error("--mc-runs must be an integer >= 1.")

    if not args.mc_only:
        run_sat_benchmark(repeats=args.sat_repeats, results_dir=RESULTS_DIR)
    if not args.sat_only:
        run_min_conflicts_benchmark(
            runs=args.mc_runs, base_seed=args.seed, results_dir=RESULTS_DIR
        )


if __name__ == "__main__":
    main()
