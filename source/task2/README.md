# Task 2: Adversarial Search — Tank Battle Game

Final Project for **Introduction to Artificial Intelligence (503043)** — Faculty of Information Technology, Ton Duc Thang University.

- **Instructor:** MSc. Nguyen Thanh An (`nguyenthanhan@tdtu.edu.vn`)
- **Team:** Group 8
  - **Task 2A (Game Engine, PyGame GUI & External AI Plugin):** Ha Du Tuan (524H0134)
  - **Task 2B (Adversarial Search AI & Benchmark):** Nguyen Phan Anh Tuan (524H0135)
- **Target Environment:** Python 3, macOS 13.7.8 (Ventura), Intel Core i5 CPU

---

## 1. Directory Structure

```text
source/task2/
├── engine/
│   ├── constants.py
│   ├── entities.py
│   ├── board.py
│   └── game_state.py
├── agents/
│   ├── base_agent.py
│   ├── sample_agent.py
│   ├── evaluator.py                  # [Task 2B]
│   ├── minimax_agent.py              # [Task 2B]
│   ├── alphabeta_agent.py            # [Task 2B]
│   ├── heuristic_minimax_agent.py    # [Task 2B]
│   └── heuristic_alphabeta_agent.py  # [Task 2B]
├── gui/
│   ├── plugin_loader.py
│   └── pygame_ui.py
├── results/
│   ├── benchmark_results.csv
│   ├── benchmark_time.png
│   └── benchmark_states.png
├── main.py
├── test_engine.py
├── benchmark.py                      # [Task 2B]
├── requirements.txt
└── README.md
```

---

## 2. Installation

Navigate to `source/task2/` and install the required dependencies:

```bash
cd source/task2
pip install -r requirements.txt
```

---

## 3. Usage

Run all commands below from the `source/task2/` directory.

### Run Game Engine Tests (Headless)
```bash
python test_engine.py
```

### Launch PyGame GUI (Map, Agent & Plugin Menu)
```bash
python main.py
```

### Launch via CLI Arguments
Specify a map, agents (`human`, `random`, Task 2B agent names, or paths to external `.py` files), and turn delay directly from the terminal:

```bash
python main.py --map Classic --p0 agents/sample_agent.py --p1 random --speed 200 --autostart
```

Supported arguments:
- `--map`: Preset map name (`Classic`, `Open Arena`, `Fortress`) or path to a custom ASCII map file.
- `--p0`: Agent for Player 0 (MAX) — `human`, `random`, Task 2B agent name, or path to a `.py` file.
- `--p1`: Agent for Player 1 (MIN) — `human`, `random`, Task 2B agent name, or path to a `.py` file.
- `--speed`: Delay between AI turns in milliseconds (default: `400`).
- `--autostart`: Skip the setup menu and start the match immediately.

### Run Headless Benchmark (Task 2B)
```bash
python benchmark.py --depth 4 --repeats 3 --output-dir results
```

Supported arguments:
- `--depth`: Fixed search depth shared across all four configurations (default: `4`).
- `--repeats`: Number of runs per configuration to average execution time (default: `3`).
- `--output-dir`: Destination folder for CSV and 300 DPI PNG charts (default: `results`).

---

## 4. GUI Controls

| Key / Button | Function |
| :--- | :--- |
| `W / A / S / D` or Arrow Keys | Move or rotate tank (Human mode) |
| `Space` or `F` | Fire bullet (`FIRE`) |
| `E` or `Enter` | Stay in place (`STAY`) |
| `P` or `Play / Pause` | Pause or resume AI execution |
| `N` or `Step` | Advance exactly one AI turn and pause |
| `Slower / Faster` | Increase or decrease turn delay |
| `R` or `Restart` | Restart the current match |
| `Esc` or `Menu` | Return to the setup menu |

---

## 5. Game Rules Summary

- **Default Map:** 180-degree symmetric `13 x 13` grid; `Base_MAX` at `(12, 6)`, `Base_MIN` at `(0, 6)`, `Tank_MAX` starting at `(11, 4)` facing `UP`, `Tank_MIN` starting at `(1, 8)` facing `DOWN`.
- **Entity Stats:** Tank `6 HP`, Base `9 HP`, Wall `3 HP`, bullet damage `1 HP`.
- **In-Place Rotation:** If the target cell is blocked and the tank is facing a different direction, the move action rotates the tank in place without changing its position. If the tank is already facing the blocked direction, that move is excluded from legal actions.
- **Bullet Update (3 Cells / Game Cycle):** On player `p`'s turn, only bullets with `owner_id == p` move up to 3 cells step by step. Hitting a Wall, Base, or Tank deals `1 HP` damage and destroys the bullet. Opposing bullets meeting on the same cell cancel each other out.
- **Terminal Conditions:** A side loses immediately if its Tank or Base reaches `hp <= 0` (no respawning). The game ends after `MAX_TURNS = 200` plies; if both sides remain alive (or are destroyed simultaneously), the result is a draw.

---

## 6. Loading External AI Plugins

To load an external AI agent from a `.py` file:

1. Define a concrete subclass of `BaseAgent` (imported from `agents.base_agent`).
2. Ensure `__init__` can be instantiated with only `player_id` (any extra parameters must have default values).
3. Implement `choose_action(self, game_state)` returning one of the six valid action strings: `"MOVE_UP"`, `"MOVE_DOWN"`, `"MOVE_LEFT"`, `"MOVE_RIGHT"`, `"FIRE"`, `"STAY"`.

Minimal example:

```python
from agents.base_agent import BaseAgent
from engine.constants import ACTION_STAY


class CustomAgent(BaseAgent):
    def __init__(self, player_id, name="CustomAgent"):
        super().__init__(player_id, name)

    def choose_action(self, game_state):
        legal_actions = game_state.get_legal_actions(self.player_id)
        if len(legal_actions) == 0:
            return ACTION_STAY
        return legal_actions[0]
```

Load the file from the setup menu via **Load Plugin (.py)...** or pass its path via `--p0` / `--p1`. The engine always passes an independent `state.clone()` into `choose_action()`. Invalid actions or runtime exceptions safely fall back to `"STAY"`.

---

## 7. AI Configurations & Benchmark Results (Task 2B)

All four adversarial search configurations inherit from `BaseAgent` and operate directly on the headless `GameState`:

1. **Minimax (`agents/minimax_agent.py`)**: Depth-limited standard Minimax without pruning or intermediate evaluation (evaluates terminal states via `GameState.get_utility()` and returns `0.0` at non-terminal cutoffs).
2. **Alpha-Beta (`agents/alphabeta_agent.py`)**: Standard Minimax enhanced with Alpha-Beta pruning (`alpha >= beta` cutoffs) without intermediate heuristics.
3. **Heuristic Minimax (`agents/heuristic_minimax_agent.py`)**: Depth-limited Minimax using `TankEvaluator.evaluate()`, combining Tank/Base HP (with critical low-HP penalties), base shield wall HP, obstacle-aware Dijkstra path distance, dynamic base-defense raid severity, range-weighted line-of-sight alignment, 6-cell incoming bullet threat, and close-range tank engagement bonus (clamped to `[-9000, +9000]`), plus root-level stall/repetition prevention.
4. **Heuristic Alpha-Beta (`agents/heuristic_alphabeta_agent.py`)**: Real-time agent combining `TankEvaluator`, Alpha-Beta pruning, tactical move ordering (`order_actions()`), transposition table caching (`GameState.get_state_key()`), and iterative deepening with a `250 ms` per-turn time budget (switched to fixed-depth mode in `benchmark.py` for fair comparison).

### Benchmark Summary (Depth = 4, Averaged Over 3 Runs)

| Scenario | Agent | Execution Time (ms) | Explored States | Max Depth | Action Chosen |
| :--- | :--- | ---: | ---: | ---: | :--- |
| Opening | Minimax | 17.750 | 1402 | 4 | MOVE_UP |
| Opening | Alpha-Beta | 1.900 | 123 | 4 | MOVE_UP |
| Opening | Heuristic Minimax | 47.026 | 1402 | 4 | MOVE_UP |
| Opening | Heuristic Alpha-Beta | 6.518 | 111 | 4 | MOVE_UP |
| Mid-game Combat | Minimax | 15.892 | 1541 | 4 | MOVE_UP |
| Mid-game Combat | Alpha-Beta | 1.336 | 127 | 4 | MOVE_UP |
| Mid-game Combat | Heuristic Minimax | 38.241 | 1541 | 4 | MOVE_LEFT |
| Mid-game Combat | Heuristic Alpha-Beta | 10.054 | 324 | 4 | MOVE_LEFT |
| Low-HP Endgame | Minimax | 11.368 | 1505 | 4 | MOVE_UP |
| Low-HP Endgame | Alpha-Beta | 1.456 | 163 | 4 | MOVE_UP |
| Low-HP Endgame | Heuristic Minimax | 31.588 | 1505 | 4 | MOVE_UP |
| Low-HP Endgame | Heuristic Alpha-Beta | 3.182 | 91 | 4 | MOVE_UP |

### Key Findings
- **Search Space Reduction & Speedup:** Compared to `Heuristic Minimax`, `Heuristic Alpha-Beta` prunes **78.97%–93.95%** of explored states (average **88.17%** reduction) and achieves a **3.80x–9.93x** speedup (average **5.92x** faster) while selecting identical optimal actions.
- **Tactical Quality:** In `Mid-game Combat`, both non-heuristic baselines blindly select `MOVE_UP` into an incoming enemy bullet, whereas both heuristic agents correctly dodge with `MOVE_LEFT`.
- **Visual Outputs:** Generated charts are saved in `results/benchmark_time.png` and `results/benchmark_states.png` (300 DPI).
