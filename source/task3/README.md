# Task 3: Kakuro Solver (Constraint Satisfaction Problems)

Kakuro is modelled as a CSP and solved by backtracking search combined with constraint
propagation and the ordering heuristics from Lecture 08. A PyGame visualizer replays the
search step by step, showing variable domains, propagation and backtracking.

## 1. Setup

Python 3.10 – 3.13. From this folder (`source/task3`):

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Usage

All commands are run from `source/task3`.

| Goal | Command |
|---|---|
| Solve every puzzle in `puzzles/` with the full solver | `python main.py solve` |
| Solve one puzzle and check uniqueness | `python main.py solve test_9x9 --unique` |
| Try another configuration | `python main.py solve test_9x9 --inference fc --var mrv --value natural` |
| Plain backtracking (no propagation, domains 1..9) | `python main.py solve example_5x5 --inference none --var static --value natural --no-combo` |
| Open the visualizer | `python main.py ui` |
| Open the visualizer on one puzzle in plain-backtracking mode | `python main.py ui example_5x5 --preset 3` |
| Benchmark all configurations | `python main.py benchmark --repeats 10` |
| Stability test (shuffled variable orders) | `python main.py stability --runs 20` |
| Unit tests | `python -m unittest discover -s tests -t .` |

Options for `solve`:

- `--inference {none, fc, ac3}`: no propagation, forward checking, or MAC (AC-3 after every assignment)
- `--var {static, mrv, mrv-degree}`: variable ordering
- `--value {natural, lcv}`: value ordering
- `--no-combo`: start every domain at 1..9 instead of filtering by sum combinations
- `--no-preprocess`: skip the AC-3 pass over all runs before search

### Visualizer controls

| Button | Key | Action |
|---|---|---|
| `<< Back` / `Step >>` | Left / Right | Move one search event backward / forward |
| `Play` / `Pause` | Space | Auto-play |
| `Slower` / `Faster` | Down / Up | Change playback speed (1 – 120 steps/s) |
| `End` | E | Jump to the final state |
| `Mode` | M | Switch solver configuration (full, FC + MRV + LCV, FC + MRV, plain BT) |
| `Puzzle` | P | Switch puzzle |
| | R | Restart replay |

Click or drag the progress bar to jump to any step. Hover over a white cell to see its exact
domain and the two run constraints it belongs to.

Cell colours: yellow with an orange border = variable being considered, blue border and light
blue fill = run constraint(s) being revised, orange = domain reduced in this step, green =
assigned, red = dead end (empty domain), pink = value undone by backtracking. Small digits are the current domain; red struck digits
were removed in the current step.

### Puzzle file format

Plain text in `puzzles/`, one board row per line, cells separated by spaces:

```
#     #      21\    14\    #
#     14\12  .      .      11\
\21   .      .      .      .
\11   .      .      .      .
#     \16    .      .      #
```

(this is `puzzles/example_5x5.txt`, the example board from the assignment)

`#` is a block, `.` an empty cell and `D\A` a clue cell with the down sum `D` and the across
sum `A` (either may be omitted). Lines starting with `;` are comments. Any new `.txt` file
dropped in `puzzles/` is picked up by `solve`, `ui` and `benchmark`.

## 3. CSP formulation

- **Variables** `X`: every white cell `(r, c)`.
- **Domains** `D`: `{1, …, 9}`. Before search each domain is reduced to the digits that appear
  in at least one valid combination of *both* runs through the cell
  (e.g. a 2-cell run with sum 3 only allows `{1, 2}`).
- **Constraints** `C`: one n-ary constraint per run (horizontal or vertical sequence of white
  cells after a clue): `Alldiff(run)` and `sum(run) = clue`.

## 4. Algorithms

| Component | Implementation |
|---|---|
| Sum-combination table | `csp.sum_combinations(total, length)` enumerates all sets of distinct digits, cached |
| Constraint revision | `KakuroCSP.revise(run, domains)`: a digit stays in a cell's domain only if some valid combination contains it **and** the other cells can be matched to the remaining digits (bipartite matching). This is generalized arc consistency for the combined sum + Alldiff constraint. |
| Constraint propagation | AC-3 worklist over runs: when a cell's domain shrinks, the other run through that cell is re-queued (`inference.py`). Run once before search. |
| Inference during search | `none`: consistency check only. `fc`: revise only the runs of the assigned cell (forward checking for n-ary constraints; because the revision is full GAC on those runs it prunes more than textbook binary FC). `ac3`: MAC, propagate until fixpoint. |
| Variable ordering | `static`, `mrv` (fewest remaining values), `mrv-degree` (MRV, ties broken by number of unassigned neighbours) |
| Value ordering | `natural` or `lcv` (least constraining value: the digit that removes the fewest values from neighbouring cells) |
| Backtracking | Recursive search with domain copies per level (`solver.py`); every solution is re-verified against all runs. |

## 5. Project layout

```
task3/
├── kakuro/
│   ├── board.py        # puzzle parsing, cells and runs
│   ├── csp.py          # CSP model, sum combinations, GAC revise
│   ├── inference.py    # no inference / forward checking / MAC (AC-3)
│   ├── solver.py       # backtracking search, MRV, degree, LCV, statistics
│   ├── trace.py        # records search events for replay
│   └── visualizer.py   # PyGame UI
├── puzzles/            # example_5x5.txt, test_9x9.txt, ...
├── results/            # benchmark.* and stability.* (generated)
├── tests/              # unittest suite
├── benchmark.py
├── stability.py
├── main.py
└── requirements.txt
```

## 6. Benchmark

`python main.py benchmark` runs seven configurations on every puzzle with the same time limit
and reports mean time, assignments, backtracks, constraint revisions, pruned values and maximum
search depth. Results are saved to `results/benchmark.csv`, `results/benchmark.md` and
`results/benchmark.png`.

## 7. Stability

`python main.py stability` repeats every configuration with the variable order shuffled by a
seed (it changes the static order and the MRV tie-breaking). For each configuration it reports
how many runs finished within the time limit (2 s by default), whether every run returned the
same solution, and the spread of time and assignments. A configuration stops after three runs
hit the limit. Results are saved to `results/stability.csv`, `results/stability.md` and
`results/stability.png`.

On `test_9x9`, the configurations without propagation solve the puzzle quickly only with the
default row-by-row order and time out once the order is shuffled. Plain forward checking varies
from about 100 to 60,000 assignments. With MRV the spread drops to 48–106 assignments, and MAC
needs exactly 48 assignments with no backtracking for every order.
