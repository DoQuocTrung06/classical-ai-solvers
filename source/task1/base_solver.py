from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING or __package__:
    from .board import NQueenBoard
else:
    from board import NQueenBoard

TIME_EPS: float = 1e-9


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_valid_duration(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0.0
    )


@dataclass(frozen=True, kw_only=True)
class SolveResult:
    """Standard immutable result container returned by all N-Queen solvers."""

    solver_name: str
    n: int
    solved: bool
    board: Optional[NQueenBoard]
    solve_time: float
    total_time: float

    def __post_init__(self) -> None:
        if not isinstance(self.solver_name, str) or not self.solver_name.strip():
            raise ValueError(
                f"solver_name must be a non-empty string, got {self.solver_name!r}."
            )
        if not _is_strict_int(self.n) or self.n < 1:
            raise ValueError(f"n must be an integer >= 1, got {self.n!r}.")
        if not isinstance(self.solved, bool):
            raise ValueError(f"solved must be a bool, got {self.solved!r}.")
        if not _is_valid_duration(self.solve_time):
            raise ValueError(
                f"solve_time must be a finite number >= 0, got {self.solve_time!r}."
            )
        if not _is_valid_duration(self.total_time):
            raise ValueError(
                f"total_time must be a finite number >= 0, got {self.total_time!r}."
            )
        if self.total_time + TIME_EPS < self.solve_time:
            raise ValueError(
                f"total_time ({self.total_time}) cannot be less than solve_time ({self.solve_time})."
            )

        if self.solved:
            if not isinstance(self.board, NQueenBoard):
                raise ValueError("board must be an NQueenBoard instance when solved is True.")
            if self.board.size != self.n:
                raise ValueError(
                    f"board.size ({self.board.size}) must match n ({self.n})."
                )
            if not self.board.is_valid():
                raise ValueError("board must be a valid N-Queen solution when solved is True.")
        else:
            if self.board is not None:
                raise ValueError("board must be None when solved is False.")


class BaseNQueenSolver(ABC):
    """Abstract base class defining the common interface for N-Queen solvers."""

    def __init__(self, n: int) -> None:
        if not _is_strict_int(n) or n < 1:
            raise ValueError(f"Board size n must be an integer >= 1, got {n!r}.")
        self._n: int = n

    @property
    def n(self) -> int:
        return self._n

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable identifier of the solver."""

    @abstractmethod
    def solve(self) -> SolveResult:
        """Execute the solver and return a standardized SolveResult."""
