from dataclasses import dataclass
from pathlib import Path

BLOCK = "block"
CLUE = "clue"
WHITE = "white"

ACROSS = "across"
DOWN = "down"


@dataclass(frozen=True)
class Run:
    index: int
    direction: str
    clue: tuple
    total: int
    cells: tuple

    def __len__(self):
        return len(self.cells)

    def label(self):
        r, c = self.clue
        return f"{self.direction} {self.total} @({r},{c})"


class KakuroBoard:
    def __init__(self, tokens, name="puzzle"):
        self.name = name
        self.rows = len(tokens)
        self.cols = len(tokens[0]) if tokens else 0
        if any(len(row) != self.cols for row in tokens):
            raise ValueError(f"{name}: all rows must have the same number of cells")

        self.kinds = {}
        self.clues = {}
        for r, row in enumerate(tokens):
            for c, token in enumerate(row):
                self._parse_token(r, c, token)

        self.white_cells = [pos for pos, kind in sorted(self.kinds.items()) if kind == WHITE]
        self.runs = self._build_runs()
        self._validate()

    @classmethod
    def from_text(cls, text, name="puzzle"):
        tokens = []
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith(";"):
                continue
            tokens.append(line.split())
        return cls(tokens, name)

    @classmethod
    def from_file(cls, path):
        path = Path(path)
        return cls.from_text(path.read_text(encoding="utf-8"), path.stem)

    def _parse_token(self, r, c, token):
        if token in ("#", "X", "x"):
            self.kinds[(r, c)] = BLOCK
        elif token in (".", "_", "0"):
            self.kinds[(r, c)] = WHITE
        elif "\\" in token:
            down, across = token.split("\\", 1)
            self.kinds[(r, c)] = CLUE
            self.clues[(r, c)] = (int(down) if down else None, int(across) if across else None)
        else:
            raise ValueError(f"{self.name}: unknown token {token!r} at ({r},{c})")

    def is_white(self, r, c):
        return self.kinds.get((r, c)) == WHITE

    def _collect(self, r, c, dr, dc):
        cells = []
        r, c = r + dr, c + dc
        while self.is_white(r, c):
            cells.append((r, c))
            r, c = r + dr, c + dc
        return tuple(cells)

    def _build_runs(self):
        runs = []
        for pos in sorted(self.clues):
            down, across = self.clues[pos]
            r, c = pos
            if across is not None:
                runs.append(Run(len(runs), ACROSS, pos, across, self._collect(r, c, 0, 1)))
            if down is not None:
                runs.append(Run(len(runs), DOWN, pos, down, self._collect(r, c, 1, 0)))
        return runs

    def _validate(self):
        covered = set()
        for run in self.runs:
            if not 1 <= len(run) <= 9:
                raise ValueError(f"{self.name}: run {run.label()} has {len(run)} cells")
            low = sum(range(1, len(run) + 1))
            high = sum(range(10 - len(run), 10))
            if not low <= run.total <= high:
                raise ValueError(f"{self.name}: run {run.label()} has impossible total")
            covered.update(run.cells)
        missing = set(self.white_cells) - covered
        if missing:
            raise ValueError(f"{self.name}: white cells without a clue: {sorted(missing)}")

    def to_text(self, solution=None):
        lines = []
        for r in range(self.rows):
            row = []
            for c in range(self.cols):
                kind = self.kinds[(r, c)]
                if kind == BLOCK:
                    row.append("#")
                elif kind == CLUE:
                    down, across = self.clues[(r, c)]
                    row.append(f"{down or ''}\\{across or ''}")
                else:
                    row.append(str(solution[(r, c)]) if solution else ".")
            lines.append(" ".join(f"{cell:>5}" for cell in row))
        return "\n".join(lines)
