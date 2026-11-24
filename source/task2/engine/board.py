from pathlib import Path

from engine.constants import (
    BASE_INITIAL_HP,
    DIR_DOWN,
    DIR_UP,
    PLAYER_MAX,
    PLAYER_MIN,
    SYMBOL_BASE_MAX,
    SYMBOL_BASE_MIN,
    SYMBOL_EMPTY,
    SYMBOL_TANK_MAX,
    SYMBOL_TANK_MIN,
    SYMBOL_WALL,
    TANK_INITIAL_HP,
    WALL_INITIAL_HP,
)
from engine.entities import Base, Tank


DEFAULT_MAP_ASCII = (
    ".....#b#.....\n"
    ".....###m....\n"
    "..##.....##..\n"
    "..#..###..#..\n"
    "....#...#....\n"
    ".##.......##.\n"
    "....#.#.#....\n"
    ".##.......##.\n"
    "....#...#....\n"
    "..#..###..#..\n"
    "..##.....##..\n"
    "....M###.....\n"
    ".....#B#....."
)

OPEN_ARENA_MAP_ASCII = (
    ".....#b#.....\n"
    ".....###m....\n"
    ".............\n"
    "...##...##...\n"
    ".............\n"
    "..#.......#..\n"
    ".....###.....\n"
    "..#.......#..\n"
    ".............\n"
    "...##...##...\n"
    ".............\n"
    "....M###.....\n"
    ".....#B#....."
)

FORTRESS_MAP_ASCII = (
    ".....#b#.....\n"
    ".##..###m.##.\n"
    ".#.........#.\n"
    "...###.###...\n"
    ".#.#.....#.#.\n"
    "...#..#..#...\n"
    ".##..#.#..##.\n"
    "...#..#..#...\n"
    ".#.#.....#.#.\n"
    "...###.###...\n"
    ".#.........#.\n"
    ".##.M###..##.\n"
    ".....#B#....."
)

PRESET_MAPS = {
    "Classic": DEFAULT_MAP_ASCII,
    "Open Arena": OPEN_ARENA_MAP_ASCII,
    "Fortress": FORTRESS_MAP_ASCII,
}


class Board:
    def __init__(self, rows, cols, tanks, bases, walls, name="Classic"):
        self.rows = rows
        self.cols = cols
        self.tanks = tanks
        self.bases = bases
        self.walls = walls
        self.name = name

    @classmethod
    def get_preset_names(cls):
        names = []
        for map_name in PRESET_MAPS:
            names.append(map_name)
        return names

    @classmethod
    def from_preset(cls, preset_name):
        if preset_name not in PRESET_MAPS:
            raise ValueError("Unknown preset map: " + str(preset_name))
        return cls.from_ascii(PRESET_MAPS[preset_name], preset_name)

    @classmethod
    def create_default(cls):
        return cls.from_ascii(DEFAULT_MAP_ASCII, "Classic")

    @classmethod
    def from_file(cls, file_path, name=None):
        path = Path(file_path)
        raw_content = path.read_text(encoding="utf-8")
        map_name = name
        if map_name is None:
            map_name = path.stem
        return cls.from_ascii(raw_content, map_name)

    @classmethod
    def from_ascii(cls, raw_map, name="Custom"):
        if isinstance(raw_map, str):
            raw_lines = raw_map.splitlines()
        else:
            raw_lines = raw_map

        lines = []
        for line in raw_lines:
            cleaned = line.strip()
            if len(cleaned) > 0:
                lines.append(cleaned)

        if len(lines) == 0:
            raise ValueError("Map content is empty.")

        rows = len(lines)
        cols = len(lines[0])
        for line in lines:
            if len(line) != cols:
                raise ValueError("All map rows must have the same length.")

        tanks = {}
        bases = {}
        walls = {}

        for r in range(rows):
            for c in range(cols):
                ch = lines[r][c]
                if ch == SYMBOL_EMPTY:
                    continue
                elif ch == SYMBOL_WALL:
                    walls[(r, c)] = WALL_INITIAL_HP
                elif ch == SYMBOL_BASE_MAX:
                    bases[PLAYER_MAX] = Base(PLAYER_MAX, r, c, BASE_INITIAL_HP)
                elif ch == SYMBOL_BASE_MIN:
                    bases[PLAYER_MIN] = Base(PLAYER_MIN, r, c, BASE_INITIAL_HP)
                elif ch == SYMBOL_TANK_MAX:
                    tanks[PLAYER_MAX] = Tank(PLAYER_MAX, r, c, DIR_UP, TANK_INITIAL_HP)
                elif ch == SYMBOL_TANK_MIN:
                    tanks[PLAYER_MIN] = Tank(PLAYER_MIN, r, c, DIR_DOWN, TANK_INITIAL_HP)
                else:
                    raise ValueError("Unknown map symbol: " + str(ch))

        if PLAYER_MAX not in tanks or PLAYER_MIN not in tanks:
            raise ValueError("Map must contain both M (Tank MAX) and m (Tank MIN).")
        if PLAYER_MAX not in bases or PLAYER_MIN not in bases:
            raise ValueError("Map must contain both B (Base MAX) and b (Base MIN).")

        return cls(rows, cols, tanks, bases, walls, name)

    def create_initial_components(self):
        copied_tanks = {}
        for player_id in self.tanks:
            copied_tanks[player_id] = self.tanks[player_id].clone()

        copied_bases = {}
        for player_id in self.bases:
            copied_bases[player_id] = self.bases[player_id].clone()

        copied_walls = {}
        for pos in self.walls:
            copied_walls[pos] = self.walls[pos]

        return copied_tanks, copied_bases, copied_walls