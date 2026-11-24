from dataclasses import dataclass, field

from .solver import SearchLimitReached


@dataclass
class Frame:
    kind: str
    message: str
    domains: dict
    assignment: dict
    cell: tuple = None
    value: int = None
    depth: int = 0
    removed: dict = field(default_factory=dict)
    runs: tuple = ()
    nodes: int = 0
    backtracks: int = 0
    pruned: int = 0


class TraceRecorder:
    def __init__(self, max_frames=50000):
        self.max_frames = max_frames
        self.frames = []
        self.truncated = False
        self._nodes = 0
        self._backtracks = 0
        self._pruned = 0

    def __call__(self, event):
        if len(self.frames) >= self.max_frames:
            self.truncated = True
            raise SearchLimitReached

        removed = {}
        runs = set()
        for pruning in event.prunings:
            removed.setdefault(pruning.cell, set()).update(pruning.removed)
            runs.add(pruning.run.index)
            self._pruned += len(pruning.removed)
        if event.kind == "assign":
            self._nodes += 1
        elif event.kind == "backtrack":
            self._backtracks += 1

        self.frames.append(Frame(
            kind=event.kind,
            message=event.message,
            domains={cell: frozenset(values) for cell, values in event.domains.items()},
            assignment=dict(event.assignment),
            cell=event.cell,
            value=event.value,
            depth=event.depth,
            removed=removed,
            runs=tuple(sorted(runs)),
            nodes=self._nodes,
            backtracks=self._backtracks,
            pruned=self._pruned,
        ))
