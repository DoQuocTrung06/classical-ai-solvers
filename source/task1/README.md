# Task 1: N-Queen Solver (Propositional Logic & Local Search)

## Overview
- Propositional Logic formulation (`CNFEncoder`) and SAT-based solving using `Glucose3` from PySAT (`PySATNQueenSolver`).
- Local Search solving using standard `Min-Conflicts` (`MinConflictsSolver`) and the proposed Least-Moved Max-Conflicts heuristic (`HeuristicMinConflictsSolver`).

## Project Structure
```text
source/task1/
├── board.py                 # NQueenBoard entity and independent O(N) validation
├── base_solver.py           # SolveResult invariants and BaseNQueenSolver ABC
├── sat_solver.py            # Constraint discovery, CNF encoding, PySAT Glucose3 solver
├── min_conflicts_solver.py  # Standard Min-Conflicts and LMMC heuristic solver
├── main.py                  # CLI demo for solving any board size N
├── experiment.py            # Reproducible benchmarks exporting CSVs and 300 DPI PNGs
├── requirements.txt         # Task 1 dependencies
└── results/                 # Generated benchmark CSV files and plots
```

## Setup
Requires Python 3.10+. Install dependencies from `source/task1`:
```bash
pip install -r requirements.txt
```

## Usage
Run all commands from `source/task1/`:

1. Solve a single board size (default `N=8`):
```bash
python3 main.py --n 8
```

2. Run full experimental benchmarks (SAT for `N=4..50` and Min-Conflicts for `N=8..500`):
```bash
python3 experiment.py
```

Generated artifacts in `source/task1/results/`:
- `sat_benchmark.csv` and `sat_benchmark.png`
- `min_conflicts_benchmark.csv` and `min_conflicts_benchmark.png`
