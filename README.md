# Classical AI Solvers

A collection of classical Artificial Intelligence solvers designed and implemented in Python following Object-Oriented Programming (OOP) principles. The repository covers three core paradigms: **Propositional Logic & Local Search (N-Queen)**, **Adversarial Search (Tank Battle)**, and **Constraint Satisfaction Problems (Kakuro)**.

---

## 1. Repository Structure

```text
classical-ai-solvers/
├── source/
│   ├── task1/                 # N-Queen: Propositional Logic (CNF + PySAT Glucose3) & Min-Conflicts
│   │   ├── README.md
│   │   └── requirements.txt
│   ├── task2/                 # Tank Battle: Adversarial Search (4 configs) + PyGame GUI + Agent Loader
│   │   ├── README.md
│   │   └── requirements.txt
│   └── task3/                 # Kakuro: CSP (Constraint Propagation + Backtracking) + Visualizer UI
│       ├── README.md
│       └── requirements.txt
├── .gitattributes
├── .gitignore
├── requirements.txt           # Combined dependencies for all tasks
└── README.md
```

---

## 2. Prerequisites

- **Python:** 3.10 - 3.12 (tested on Python 3.12)
- **Operating Systems:** Cross-platform (macOS 13.7.8 Ventura Intel Core i5 / Windows 10-11 / Linux)
- **Recommended Editor:** Visual Studio Code

---

## 3. Step-by-Step Environment Setup

### Step 1: Obtain the Project

Clone the repository (for team members) or navigate into the extracted project directory (for evaluation):

```bash
git clone https://github.com/DoQuocTrung06/classical-ai-solvers.git
cd classical-ai-solvers
```

### Step 2: Create and Activate a Virtual Environment

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

Upgrade `pip` and install all project dependencies from the root `requirements.txt`:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Alternatively, each task can be set up independently using its own requirements file:
```bash
pip install -r source/task1/requirements.txt
pip install -r source/task2/requirements.txt
pip install -r source/task3/requirements.txt
```

### Step 4: Verify Installation

Run the following command to confirm that all core libraries are installed properly:

```bash
python -c "from pysat.solvers import Glucose3; import pygame, numpy, matplotlib; print('Environment ready')"
```

---

## 4. Modules Overview & Execution

Each task is self-contained inside `source/` with its own `README.md` and `requirements.txt`.

| Module | Topic | Core Techniques | Documentation |
| :--- | :--- | :--- | :--- |
| `source/task1/` | N-Queen Solver | Propositional Logic, CNF, PySAT (`Glucose3`), Min-Conflicts + Custom Heuristic | [Task 1 README](source/task1/README.md) |
| `source/task2/` | Tank Battle Game | Zero-Sum Game, Minimax, Alpha-Beta, Heuristic Minimax, PyGame GUI, Dynamic Agent Import | [Task 2 README](source/task2/README.md) |
| `source/task3/` | Kakuro Solver | CSP Formulation, Constraint Propagation, Backtracking, MRV/DH/LCV, Step-by-Step Visualizer UI | [Task 3 README](source/task3/README.md) |

*(Exact CLI commands for running each task and reproducing benchmarks are documented in each task's `README.md`.)*

---

## 5. Development Guidelines (For Contributors)

1. **Branching:** Do not commit directly to `main`. Create a dedicated branch per module (`task1`, `task2-engine`, `task2-ai`, `task3-kakuro`) and open a Pull Request to merge into `main`.
2. **Object-Oriented Design:** Structure all solvers, game entities, and UI components as clean, modular classes.
3. **Cross-Platform Compatibility:** Always use `pathlib.Path` or `os.path.join` for file paths and avoid OS-specific fonts or commands so the project runs identically on macOS and Windows.
4. **Reproducibility:** Keep all cell outputs intact in any `.ipynb` experiment notebooks and update the corresponding `requirements.txt` whenever a new package is added.
