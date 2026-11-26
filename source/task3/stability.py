import csv
import statistics
from pathlib import Path

from benchmark import CONFIGS
from kakuro import KakuroBoard, KakuroCSP, KakuroSolver

FIELDS = ["puzzle", "config", "runs", "solved", "same_solution", "time_mean_ms", "time_std_ms",
          "time_max_ms", "assign_mean", "assign_min", "assign_max", "backtrack_mean"]


def run_stability(paths, runs=20, time_limit=2.0, output_dir=Path("results"), max_timeouts=3):
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    samples = {}
    for path in paths:
        board = KakuroBoard.from_file(path)
        csp = KakuroCSP(board)
        print(f"\n{board.name}: {runs} runs per configuration, variable order shuffled by seed")
        print(f"{'config':<30}{'solved':>8}{'same':>6}{'time ms (mean+/-std)':>22}"
              f"{'assign min/mean/max':>22}")
        for name, config in CONFIGS:
            times, nodes, backtracks, solutions = [], [], [], []
            timeouts = 0
            for seed in range(runs):
                solver = KakuroSolver(csp, config, time_limit=time_limit, seed=seed)
                solution = solver.solve()
                if solution is not None and not csp.is_solution(solution):
                    raise RuntimeError(f"{name} returned an invalid solution")
                times.append(solver.stats.time_ms)
                nodes.append(solver.stats.nodes)
                backtracks.append(solver.stats.backtracks)
                solutions.append(solution)
                timeouts += solver.stats.limit_reached
                if timeouts >= max_timeouts:
                    break

            done = len(solutions)
            found = [s for s in solutions if s is not None]
            same = bool(found) and all(s == found[0] for s in found)
            row = {
                "puzzle": board.name,
                "config": name,
                "runs": done,
                "solved": len(found),
                "same_solution": ("yes" if same else "no") if found else "-",
                "time_mean_ms": round(statistics.mean(times), 3),
                "time_std_ms": round(statistics.pstdev(times), 3),
                "time_max_ms": round(max(times), 3),
                "assign_mean": round(statistics.mean(nodes), 1),
                "assign_min": min(nodes),
                "assign_max": max(nodes),
                "backtrack_mean": round(statistics.mean(backtracks), 1),
            }
            rows.append(row)
            samples[(board.name, name)] = nodes
            spread = f"{row['assign_min']}/{row['assign_mean']:.0f}/{row['assign_max']}"
            timing = f"{row['time_mean_ms']:.2f} +/- {row['time_std_ms']:.2f}"
            print(f"{name:<30}{row['solved']:>5}/{done:<2}{row['same_solution']:>6}"
                  f"{timing:>22}{spread:>22}")

    with open(output_dir / "stability.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    write_markdown(rows, output_dir / "stability.md", runs)
    plot(samples, output_dir / "stability.png")
    print(f"\nResults written to {output_dir}")
    return rows


def write_markdown(rows, path, runs):
    lines = [
        f"Up to {runs} runs per configuration; seed k shuffles the variable order used by static "
        "ordering and by MRV tie-breaking. A configuration stops after 3 runs that hit the time "
        "limit; 'Solved' counts runs finished within the limit.",
        "",
        "| Puzzle | Configuration | Solved | Same solution | Time (ms) | Max time (ms) | "
        "Assignments min / mean / max | Backtracks (mean) |",
        "|---|---|---:|---|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['puzzle']} | {row['config']} | {row['solved']}/{row['runs']} | "
            f"{row['same_solution']} | {row['time_mean_ms']:.2f} ± {row['time_std_ms']:.2f} | "
            f"{row['time_max_ms']:.2f} | {row['assign_min']} / {row['assign_mean']} / "
            f"{row['assign_max']} | {row['backtrack_mean']} |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def plot(samples, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    puzzles = list(dict.fromkeys(puzzle for puzzle, _ in samples))
    configs = [name for name, _ in CONFIGS]
    fig, axes = plt.subplots(1, len(puzzles), figsize=(6 * len(puzzles), 4.5), squeeze=False)
    for axis, puzzle in zip(axes[0], puzzles):
        axis.boxplot([samples[(puzzle, name)] for name in configs])
        axis.set_yscale("log")
        axis.set_title(f"{puzzle}: assignments over shuffled variable orders")
        axis.set_xticks(range(1, len(configs) + 1))
        axis.set_xticklabels(configs, rotation=30, ha="right", fontsize=8)
        axis.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
