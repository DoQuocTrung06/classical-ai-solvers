import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from agents.alphabeta_agent import AlphaBetaAgent
from agents.heuristic_alphabeta_agent import HeuristicAlphaBetaAgent
from agents.heuristic_minimax_agent import HeuristicMinimaxAgent
from agents.minimax_agent import MinimaxAgent
from engine.board import Board
from engine.constants import DIR_DOWN, DIR_RIGHT, DIR_UP, PLAYER_MAX, PLAYER_MIN
from engine.entities import Base, Bullet, Tank
from engine.game_state import GameState


def build_scenarios():
    opening = GameState.from_board(Board.from_preset("Classic"))

    midgame_walls = {
        (0, 5): 3,
        (0, 7): 3,
        (1, 5): 2,
        (1, 6): 1,
        (1, 7): 3,
        (6, 4): 2,
        (6, 8): 1,
        (11, 5): 3,
        (11, 6): 2,
        (11, 7): 3,
        (12, 5): 3,
        (12, 7): 3,
    }
    midgame = GameState(
        tanks={
            PLAYER_MAX: Tank(PLAYER_MAX, 7, 6, DIR_UP, 4),
            PLAYER_MIN: Tank(PLAYER_MIN, 4, 6, DIR_DOWN, 4),
        },
        bases={
            PLAYER_MAX: Base(PLAYER_MAX, 12, 6, 7),
            PLAYER_MIN: Base(PLAYER_MIN, 0, 6, 6),
        },
        walls=midgame_walls,
        bullets=[
            Bullet(PLAYER_MIN, 5, 6, DIR_DOWN),
        ],
        current_player=PLAYER_MAX,
        turn_count=24,
    )

    endgame_walls = {
        (0, 5): 2,
        (0, 7): 2,
        (12, 5): 2,
        (12, 7): 2,
    }
    endgame = GameState(
        tanks={
            PLAYER_MAX: Tank(PLAYER_MAX, 4, 6, DIR_RIGHT, 2),
            PLAYER_MIN: Tank(PLAYER_MIN, 4, 3, DIR_RIGHT, 2),
        },
        bases={
            PLAYER_MAX: Base(PLAYER_MAX, 12, 6, 2),
            PLAYER_MIN: Base(PLAYER_MIN, 0, 6, 1),
        },
        walls=endgame_walls,
        bullets=[],
        current_player=PLAYER_MAX,
        turn_count=60,
    )

    return [
        ("Opening", opening),
        ("Mid-game Combat", midgame),
        ("Low-HP Endgame", endgame),
    ]


def build_agents(depth):
    return [
        MinimaxAgent(PLAYER_MAX, max_depth=depth, name="Minimax"),
        AlphaBetaAgent(PLAYER_MAX, max_depth=depth, name="Alpha-Beta"),
        HeuristicMinimaxAgent(PLAYER_MAX, max_depth=depth, name="Heuristic Minimax"),
        HeuristicAlphaBetaAgent(
            PLAYER_MAX,
            max_depth=depth,
            time_limit_ms=None,
            use_iterative_deepening=False,
            name="Heuristic Alpha-Beta",
        ),
    ]


def run_benchmark(depth=4, repeats=3, output_dir="results"):
    base_dir = Path(__file__).resolve().parent
    out_path = Path(output_dir)
    if not out_path.is_absolute():
        out_path = base_dir / out_path
    out_path.mkdir(parents=True, exist_ok=True)

    scenarios = build_scenarios()
    rows = []

    print(
        "{:<18} | {:<22} | {:>10} | {:>10} | {:>5} | {:<10}".format(
            "Scenario", "Agent", "Time (ms)", "States", "Depth", "Action"
        )
    )
    print("-" * 88)

    for scenario_name, base_state in scenarios:
        agents = build_agents(depth)
        for agent in agents:
            total_time = 0.0
            last_action = "STAY"
            for _ in range(repeats):
                state_copy = base_state.clone()
                last_action = agent.choose_action(state_copy)
                total_time = total_time + agent.last_execution_time_ms

            avg_time = total_time / float(repeats)
            row = {
                "Scenario": scenario_name,
                "Agent": agent.name,
                "Execution_Time_ms": round(avg_time, 3),
                "Explored_States": agent.explored_states,
                "Max_Depth": agent.max_depth_reached,
                "Action_Chosen": last_action,
            }
            rows.append(row)
            print(
                "{:<18} | {:<22} | {:>10.2f} | {:>10d} | {:>5d} | {:<10}".format(
                    scenario_name,
                    agent.name,
                    avg_time,
                    agent.explored_states,
                    agent.max_depth_reached,
                    last_action,
                )
            )

    csv_file = out_path / "benchmark_results.csv"
    with open(csv_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "Scenario",
                "Agent",
                "Execution_Time_ms",
                "Explored_States",
                "Max_Depth",
                "Action_Chosen",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    plot_charts(rows, out_path)
    print("\nSaved benchmark outputs to:", out_path)


def plot_charts(rows, out_path):
    scenarios = []
    agents = []
    for r in rows:
        if r["Scenario"] not in scenarios:
            scenarios.append(r["Scenario"])
        if r["Agent"] not in agents:
            agents.append(r["Agent"])

    bar_width = 0.18
    x_positions = list(range(len(scenarios)))

    fig, ax = plt.subplots(figsize=(8, 4.5))
    for i, agent_name in enumerate(agents):
        values = []
        for s in scenarios:
            for r in rows:
                if r["Scenario"] == s and r["Agent"] == agent_name:
                    values.append(r["Execution_Time_ms"])
                    break
        offsets = [x + (i - 1.5) * bar_width for x in x_positions]
        ax.bar(offsets, values, width=bar_width, label=agent_name)

    ax.set_xticks(x_positions)
    ax.set_xticklabels(scenarios, fontsize=10)
    ax.set_ylabel("Execution Time (ms)", fontsize=10)
    ax.set_title("Execution Time Comparison Across 4 Configurations", fontsize=11)
    ax.legend(fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(out_path / "benchmark_time.png", dpi=300)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    for i, agent_name in enumerate(agents):
        values = []
        for s in scenarios:
            for r in rows:
                if r["Scenario"] == s and r["Agent"] == agent_name:
                    values.append(r["Explored_States"])
                    break
        offsets = [x + (i - 1.5) * bar_width for x in x_positions]
        ax.bar(offsets, values, width=bar_width, label=agent_name)

    ax.set_xticks(x_positions)
    ax.set_xticklabels(scenarios, fontsize=10)
    ax.set_ylabel("Explored States", fontsize=10)
    ax.set_title("Explored States Comparison Across 4 Configurations", fontsize=11)
    ax.legend(fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(out_path / "benchmark_states.png", dpi=300)
    plt.close(fig)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Headless benchmark for Tank Battle adversarial search agents."
    )
    parser.add_argument("--depth", type=int, default=4)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output-dir", type=str, default="results")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_benchmark(depth=args.depth, repeats=args.repeats, output_dir=args.output_dir)