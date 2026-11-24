import csv
import statistics
from pathlib import Path

from kakuro import KakuroBoard, KakuroCSP, KakuroSolver, SolverConfig

CONFIGS = [
    ("Plain BT", SolverConfig("none", "static", "natural", combo_domains=False)),
    ("BT + combo domains", SolverConfig("none", "static", "natural")),
    ("FC", SolverConfig("fc", "static", "natural", preprocess=False)),
    ("FC + MRV", SolverConfig("fc", "mrv", "natural", preprocess=False)),
    ("FC + MRV + LCV", SolverConfig("fc", "mrv", "lcv", preprocess=False)),
    ("AC-3 + MAC", SolverConfig("ac3", "static", "natural")),
    ("AC-3 + MAC + MRV/Deg + LCV", SolverConfig("ac3", "mrv-degree", "lcv")),
]

FIELDS = ["puzzle", "config", "solved", "time_ms", "time_std", "assignments", "backtracks",
          "revisions", "pruned_values", "max_depth"]


def measure(csp, config, repeats, time_limit):
    times = []
    stats = None
    for _ in range(repeats):
        solver = KakuroSolver(csp, config, time_limit=time_limit)
        solution = solver.solve()
        stats = solver.stats
        times.append(stats.time_ms)
        if solution is not None and not csp.is_solution(solution):
            raise RuntimeError(f"{config.label} returned an invalid solution")
        if stats.limit_reached:
            break
    return stats, times


def run_benchmark(paths, repeats=5, time_limit=30.0, output_dir=Path("results")):
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in paths:
        board = KakuroBoard.from_file(path)
        csp = KakuroCSP(board)
        print(f"\n{board.name}: {len(csp.variables)} variables, {len(csp.constraints)} runs")
        print(f"{'config':<30}{'solved':>8}{'time (ms)':>14}{'assign':>10}{'backtr':>10}"
              f"{'revise':>10}{'pruned':>10}{'depth':>7}")
        for name, config in CONFIGS:
            stats, times = measure(csp, config, repeats, time_limit)
            row = {
                "puzzle": board.name,
                "config": name,
                "solved": "yes" if stats.solved else "timeout",
                "time_ms": round(statistics.mean(times), 3),
                "time_std": round(statistics.pstdev(times), 3),
                "assignments": stats.nodes,
                "backtracks": stats.backtracks,
                "revisions": stats.revisions,
                "pruned_values": stats.pruned_values,
                "max_depth": stats.max_depth,
            }
            rows.append(row)
            print(f"{name:<30}{row['solved']:>8}{row['time_ms']:>14.2f}{row['assignments']:>10}"
                  f"{row['backtracks']:>10}{row['revisions']:>10}{row['pruned_values']:>10}"
                  f"{row['max_depth']:>7}")

    write_csv(rows, output_dir / "benchmark.csv")
    write_markdown(rows, output_dir / "benchmark.md", repeats, time_limit)
    plot(rows, output_dir / "benchmark.png")
    print(f"\nResults written to {output_dir}")
    return rows


def write_csv(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def write_markdown(rows, path, repeats, time_limit):
    lines = [
        f"Mean of {repeats} runs, time limit {time_limit:.0f} s per run.",
        "",
        "| Puzzle | Configuration | Solved | Time (ms) | Assignments | Backtracks | Revisions | Pruned | Depth |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['puzzle']} | {row['config']} | {row['solved']} | "
            f"{row['time_ms']:.2f} ± {row['time_std']:.2f} | {row['assignments']} | "
            f"{row['backtracks']} | {row['revisions']} | {row['pruned_values']} | {row['max_depth']} |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def plot(rows, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    puzzles = list(dict.fromkeys(row["puzzle"] for row in rows))
    configs = [name for name, _ in CONFIGS]
    width = 0.8 / len(puzzles)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for axis, key, title in ((axes[0], "time_ms", "Execution time (ms)"),
                             (axes[1], "assignments", "Assignments (search nodes)")):
        for i, puzzle in enumerate(puzzles):
            values = []
            for config in configs:
                match = next(r for r in rows if r["puzzle"] == puzzle and r["config"] == config)
                values.append(max(match[key], 1e-3))
            positions = [x + (i - (len(puzzles) - 1) / 2) * width for x in range(len(configs))]
            bars = axis.bar(positions, values, width, label=puzzle)
            for bar, config in zip(bars, configs):
                match = next(r for r in rows if r["puzzle"] == puzzle and r["config"] == config)
                if match["solved"] != "yes":
                    bar.set_hatch("//")
        axis.set_yscale("log")
        axis.set_title(title)
        axis.set_xticks(range(len(configs)))
        axis.set_xticklabels(configs, rotation=30, ha="right", fontsize=8)
        axis.grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
