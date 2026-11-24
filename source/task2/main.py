import argparse
from pathlib import Path
import sys

TASK2_ROOT = str(Path(__file__).resolve().parent)
if TASK2_ROOT not in sys.path:
    sys.path.insert(0, TASK2_ROOT)

from gui.pygame_ui import TankBattleUI


def parse_args():
    parser = argparse.ArgumentParser(description="Tank Battle - Task 2A GUI & Plugin Launcher")
    parser.add_argument("--map", default="Classic", help="Preset map name or path to ASCII map file")
    parser.add_argument("--p0", default="human", help="Player 0 agent: human, random, or path to .py file")
    parser.add_argument("--p1", default="random", help="Player 1 agent: human, random, or path to .py file")
    parser.add_argument("--speed", type=int, default=400, help="Turn step delay in milliseconds")
    parser.add_argument("--autostart", action="store_true", help="Start match immediately without menu")
    return parser.parse_args()


def main():
    args = parse_args()
    app = TankBattleUI(
        initial_map=args.map,
        p0_spec=args.p0,
        p1_spec=args.p1,
        step_delay_ms=args.speed,
        autostart=args.autostart,
    )
    app.run()


if __name__ == "__main__":
    main()