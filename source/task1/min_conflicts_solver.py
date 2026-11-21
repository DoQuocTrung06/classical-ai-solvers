from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import random
import time
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING or __package__:
    from .base_solver import BaseNQueenSolver, SolveResult, _is_strict_int
    from .board import NQueenBoard
else:
    from base_solver import BaseNQueenSolver, SolveResult, _is_strict_int
    from board import NQueenBoard


@dataclass(frozen=True, kw_only=True)
class MinConflictsSolveResult(SolveResult):
    """Immutable result container for Min-Conflicts N-Queen solvers."""

    steps: int
    max_steps: int
    initial_conflicts: int
    final_conflicts: int
    seed: Optional[int] = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if not _is_strict_int(self.max_steps) or self.max_steps < 0:
            raise ValueError(
                f"max_steps must be an integer >= 0, got {self.max_steps!r}."
            )
        if not _is_strict_int(self.steps) or not (0 <= self.steps <= self.max_steps):
            raise ValueError(
                f"steps must be an integer in [0, {self.max_steps}], got {self.steps!r}."
            )
        if not _is_strict_int(self.initial_conflicts) or self.initial_conflicts < 0:
            raise ValueError(
                f"initial_conflicts must be an integer >= 0, got {self.initial_conflicts!r}."
            )
        if not _is_strict_int(self.final_conflicts) or self.final_conflicts < 0:
            raise ValueError(
                f"final_conflicts must be an integer >= 0, got {self.final_conflicts!r}."
            )
        if self.seed is not None and not _is_strict_int(self.seed):
            raise ValueError(f"seed must be None or a strict integer, got {self.seed!r}.")
        if (self.final_conflicts == 0) != self.solved:
            raise ValueError(
                f"Inconsistent result: solved={self.solved} with final_conflicts={self.final_conflicts}."
            )


class MinConflictsSolver(BaseNQueenSolver):
    """Standard Min-Conflicts local search solver for the N-Queen problem."""

    def __init__(
        self,
        n: int,
        max_steps: Optional[int] = None,
        seed: Optional[int] = None,
        initial_state: Optional[Sequence[int]] = None,
    ) -> None:
        super().__init__(n)

        resolved_max_steps = max(2000, 20 * n) if max_steps is None else max_steps
        if not _is_strict_int(resolved_max_steps) or resolved_max_steps < 0:
            raise ValueError(
                f"max_steps must be an integer >= 0, got {resolved_max_steps!r}."
            )
        if seed is not None and not _is_strict_int(seed):
            raise ValueError(f"seed must be None or a strict integer, got {seed!r}.")

        validated_init: Optional[tuple[int, ...]] = None
        if initial_state is not None:
            if isinstance(initial_state, (str, bytes)) or not isinstance(
                initial_state, Sequence
            ):
                raise ValueError("initial_state must be a sequence of row indices.")
            if len(initial_state) != n:
                raise ValueError(
                    f"initial_state length ({len(initial_state)}) must equal n ({n})."
                )
            for row in initial_state:
                if not _is_strict_int(row) or not (0 <= row < n):
                    raise ValueError(
                        f"initial_state entries must be integers in [0, {n - 1}], got {row!r}."
                    )
            validated_init = tuple(initial_state)

        self._max_steps: int = resolved_max_steps
        self._seed: Optional[int] = seed
        self._initial_state: Optional[tuple[int, ...]] = validated_init

        self._queens: list[int] = []
        self._row_counts: list[int] = []
        self._main_diag_counts: list[int] = []
        self._anti_diag_counts: list[int] = []
        self._move_counts: list[int] = []
        self._rng: random.Random = random.Random(self._seed)

    @property
    def name(self) -> str:
        return "Min-Conflicts (Standard)"

    @property
    def max_steps(self) -> int:
        return self._max_steps

    @property
    def seed(self) -> Optional[int]:
        return self._seed

    @property
    def initial_state(self) -> Optional[tuple[int, ...]]:
        return self._initial_state

    def _init_state(self) -> None:
        self._rng = random.Random(self._seed)
        n = self._n
        offset = n - 1
        if self._initial_state is not None:
            self._queens = list(self._initial_state)
        else:
            self._queens = [self._rng.randrange(n) for _ in range(n)]

        self._row_counts = [0] * n
        self._main_diag_counts = [0] * (2 * n - 1)
        self._anti_diag_counts = [0] * (2 * n - 1)
        self._move_counts = [0] * n

        for col, row in enumerate(self._queens):
            self._row_counts[row] += 1
            self._main_diag_counts[row - col + offset] += 1
            self._anti_diag_counts[row + col] += 1

    def _queen_conflicts(self, col: int) -> int:
        if not self._queens:
            raise RuntimeError("Solver state is not initialized; call solve() first.")
        row = self._queens[col]
        return (
            self._row_counts[row]
            + self._main_diag_counts[row - col + self._n - 1]
            + self._anti_diag_counts[row + col]
            - 3
        )

    def _total_attacking_pairs(self) -> int:
        pairs = 0
        for counts in (
            self._row_counts,
            self._main_diag_counts,
            self._anti_diag_counts,
        ):
            for cnt in counts:
                if cnt > 1:
                    pairs += cnt * (cnt - 1) // 2
        return pairs

    def select_variable(self, conflicted_cols: Sequence[int]) -> int:
        if not conflicted_cols:
            raise ValueError("conflicted_cols must be non-empty.")
        return self._rng.choice(conflicted_cols)

    def select_value(self, col: int) -> int:
        if not self._queens:
            raise RuntimeError("Solver state is not initialized; call solve() first.")
        if not _is_strict_int(col) or not (0 <= col < self._n):
            raise ValueError(
                f"col must be an integer in [0, {self._n - 1}], got {col!r}."
            )

        old_row = self._queens[col]
        d1_base = self._n - 1 - col
        min_conf = self._n * 3
        best_rows: list[int] = []

        for row in range(self._n):
            conflicts = (
                self._row_counts[row]
                + self._main_diag_counts[row + d1_base]
                + self._anti_diag_counts[row + col]
            )
            if row == old_row:
                conflicts -= 3

            if conflicts < min_conf:
                min_conf = conflicts
                best_rows = [row]
            elif conflicts == min_conf:
                best_rows.append(row)

        if len(best_rows) > 1 and old_row in best_rows:
            best_rows.remove(old_row)
        return best_rows[0] if len(best_rows) == 1 else self._rng.choice(best_rows)

    def _move_queen(self, col: int, new_row: int) -> None:
        old_row = self._queens[col]
        offset = self._n - 1
        if new_row != old_row:
            self._row_counts[old_row] -= 1
            self._main_diag_counts[old_row - col + offset] -= 1
            self._anti_diag_counts[old_row + col] -= 1

            self._queens[col] = new_row
            self._row_counts[new_row] += 1
            self._main_diag_counts[new_row - col + offset] += 1
            self._anti_diag_counts[new_row + col] += 1

        self._move_counts[col] += 1

    def solve(self) -> MinConflictsSolveResult:
        t_total_start = time.perf_counter()
        self._init_state()
        initial_conflicts = self._total_attacking_pairs()

        n = self._n
        offset = n - 1
        steps = 0

        t_solve_start = time.perf_counter()
        while steps < self._max_steps:
            conflicted_cols = [
                c
                for c in range(n)
                if (
                    self._row_counts[self._queens[c]]
                    + self._main_diag_counts[self._queens[c] - c + offset]
                    + self._anti_diag_counts[self._queens[c] + c]
                )
                > 3
            ]
            if not conflicted_cols:
                break
            col = self.select_variable(conflicted_cols)
            new_row = self.select_value(col)
            self._move_queen(col, new_row)
            steps += 1
        solve_time = time.perf_counter() - t_solve_start

        final_conflicts = self._total_attacking_pairs()
        solved = final_conflicts == 0
        board: Optional[NQueenBoard] = (
            NQueenBoard.from_column_positions(self._queens) if solved else None
        )
        total_time = time.perf_counter() - t_total_start

        return MinConflictsSolveResult(
            solver_name=self.name,
            n=self._n,
            solved=solved,
            board=board,
            solve_time=solve_time,
            total_time=total_time,
            steps=steps,
            max_steps=self._max_steps,
            initial_conflicts=initial_conflicts,
            final_conflicts=final_conflicts,
            seed=self._seed,
        )


class HeuristicMinConflictsSolver(MinConflictsSolver):
    """Min-Conflicts solver using Least-Moved Max-Conflicts variable selection."""

    def __init__(
        self,
        n: int,
        max_steps: Optional[int] = None,
        seed: Optional[int] = None,
        initial_state: Optional[Sequence[int]] = None,
        sample_size: int = 12,
    ) -> None:
        super().__init__(n, max_steps=max_steps, seed=seed, initial_state=initial_state)
        if not _is_strict_int(sample_size) or sample_size < 1:
            raise ValueError(
                f"sample_size must be an integer >= 1, got {sample_size!r}."
            )
        self._sample_size: int = sample_size

    @property
    def name(self) -> str:
        return "Min-Conflicts (Least-Moved Max-Conflicts)"

    @property
    def sample_size(self) -> int:
        return self._sample_size

    def select_variable(self, conflicted_cols: Sequence[int]) -> int:
        if not conflicted_cols:
            raise ValueError("conflicted_cols must be non-empty.")
        if not self._queens:
            raise RuntimeError("Solver state is not initialized; call solve() first.")

        pool = (
            conflicted_cols
            if len(conflicted_cols) <= self._sample_size
            else self._rng.sample(conflicted_cols, self._sample_size)
        )

        best_moves: Optional[int] = None
        best_conf = -1
        candidates: list[int] = []

        for col in pool:
            moves = self._move_counts[col]
            if best_moves is not None and moves > best_moves:
                continue
            conf = self._queen_conflicts(col)
            if best_moves is None or moves < best_moves or conf > best_conf:
                best_moves = moves
                best_conf = conf
                candidates = [col]
            elif conf == best_conf:
                candidates.append(col)

        return candidates[0] if len(candidates) == 1 else self._rng.choice(candidates)
