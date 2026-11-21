from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import time
from typing import TYPE_CHECKING, Optional

from pysat.solvers import Glucose3

if TYPE_CHECKING or __package__:
    from .base_solver import (
        TIME_EPS,
        BaseNQueenSolver,
        SolveResult,
        _is_strict_int,
        _is_valid_duration,
    )
    from .board import NQueenBoard
else:
    from base_solver import (
        TIME_EPS,
        BaseNQueenSolver,
        SolveResult,
        _is_strict_int,
        _is_valid_duration,
    )
    from board import NQueenBoard


@dataclass(frozen=True)
class ConstraintGroups:
    """Discovered variable groups representing N-Queen placement constraints."""

    n: int
    at_least_one_rows: tuple[tuple[int, ...], ...]
    at_most_one_rows: tuple[tuple[int, ...], ...]
    at_most_one_cols: tuple[tuple[int, ...], ...]
    at_most_one_main_diags: tuple[tuple[int, ...], ...]
    at_most_one_anti_diags: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        if not _is_strict_int(self.n) or self.n < 1:
            raise ValueError(f"Board size n must be an integer >= 1, got {self.n!r}.")
        max_var = self.n * self.n
        collections = (
            self.at_least_one_rows,
            self.at_most_one_rows,
            self.at_most_one_cols,
            self.at_most_one_main_diags,
            self.at_most_one_anti_diags,
        )
        for collection in collections:
            for group in collection:
                for var in group:
                    if not _is_strict_int(var) or not (1 <= var <= max_var):
                        raise ValueError(
                            f"Variable ID must be an integer in [1, {max_var}], got {var!r}."
                        )

    def all_at_most_one_groups(self) -> tuple[tuple[int, ...], ...]:
        return (
            self.at_most_one_rows
            + self.at_most_one_cols
            + self.at_most_one_main_diags
            + self.at_most_one_anti_diags
        )


class CNFEncoder:
    """Encodes the N-Queen problem into DIMACS CNF clauses and decodes SAT models."""

    def __init__(self, n: int) -> None:
        if not _is_strict_int(n) or n < 1:
            raise ValueError(f"Board size n must be an integer >= 1, got {n!r}.")
        self._n: int = n

    @property
    def size(self) -> int:
        return self._n

    @property
    def num_variables(self) -> int:
        return self._n * self._n

    def var_id(self, row: int, col: int) -> int:
        if not (_is_strict_int(row) and _is_strict_int(col)):
            raise ValueError(
                f"Coordinates must be strict integers, got ({row!r}, {col!r})."
            )
        if not (0 <= row < self._n and 0 <= col < self._n):
            raise ValueError(
                f"Coordinates ({row}, {col}) out of bounds for board size {self._n}."
            )
        return row * self._n + col + 1

    def decode_var(self, var_id: int) -> tuple[int, int]:
        if not _is_strict_int(var_id) or not (1 <= var_id <= self.num_variables):
            raise ValueError(
                f"var_id must be an integer in [1, {self.num_variables}], got {var_id!r}."
            )
        return divmod(var_id - 1, self._n)

    @staticmethod
    def expected_clause_count(n: int) -> int:
        if not _is_strict_int(n) or n < 1:
            raise ValueError(f"Board size n must be an integer >= 1, got {n!r}.")
        return (5 * n**3 - 6 * n**2 + 4 * n) // 3

    def discover_constraints(self) -> ConstraintGroups:
        n = self._n
        rows = tuple(
            tuple(self.var_id(r, c) for c in range(n))
            for r in range(n)
        )
        cols = tuple(
            tuple(self.var_id(r, c) for r in range(n))
            for c in range(n)
        )

        main_diags: list[tuple[int, ...]] = []
        for d in range(-(n - 2), n - 1):
            r_start = max(0, d)
            r_end = min(n, n + d)
            diag = tuple(self.var_id(r, r - d) for r in range(r_start, r_end))
            if len(diag) >= 2:
                main_diags.append(diag)

        anti_diags: list[tuple[int, ...]] = []
        for s in range(1, 2 * n - 2):
            r_start = max(0, s - (n - 1))
            r_end = min(n, s + 1)
            diag = tuple(self.var_id(r, s - r) for r in range(r_start, r_end))
            if len(diag) >= 2:
                anti_diags.append(diag)

        amo_rows = rows if n >= 2 else ()
        amo_cols = cols if n >= 2 else ()
        return ConstraintGroups(
            n=n,
            at_least_one_rows=rows,
            at_most_one_rows=amo_rows,
            at_most_one_cols=amo_cols,
            at_most_one_main_diags=tuple(main_diags),
            at_most_one_anti_diags=tuple(anti_diags),
        )

    def convert_to_cnf(self, groups: ConstraintGroups) -> list[list[int]]:
        if not isinstance(groups, ConstraintGroups):
            raise ValueError("groups must be a ConstraintGroups instance.")
        if groups.n != self._n:
            raise ValueError(
                f"ConstraintGroups size ({groups.n}) does not match encoder size ({self._n})."
            )

        clauses: list[list[int]] = [list(row) for row in groups.at_least_one_rows]
        for group in groups.all_at_most_one_groups():
            length = len(group)
            for i in range(length):
                u = group[i]
                for j in range(i + 1, length):
                    clauses.append([-u, -group[j]])
        return clauses

    def encode(self) -> list[list[int]]:
        return self.convert_to_cnf(self.discover_constraints())

    def decode_model(self, model: Sequence[int]) -> NQueenBoard:
        if isinstance(model, (str, bytes)) or not isinstance(model, Sequence):
            raise ValueError("model must be a sequence of non-zero integer literals.")

        seen_vars: set[int] = set()
        queens: list[tuple[int, int]] = []
        max_var = self.num_variables

        for lit in model:
            if not _is_strict_int(lit) or lit == 0:
                raise ValueError(f"Literal must be a non-zero strict integer, got {lit!r}.")
            var = abs(lit)
            if var > max_var:
                raise ValueError(
                    f"Literal variable {var} exceeds num_variables ({max_var})."
                )
            if var in seen_vars:
                raise ValueError(f"Duplicate or conflicting literal for variable {var}.")
            seen_vars.add(var)
            if lit > 0:
                queens.append(self.decode_var(lit))

        return NQueenBoard(self._n, queens)


@dataclass(frozen=True, kw_only=True)
class SATSolveResult(SolveResult):
    """Immutable result container for SAT-based N-Queen solvers."""

    num_variables: int
    num_clauses: int
    encode_time: float

    def __post_init__(self) -> None:
        super().__post_init__()
        if not _is_strict_int(self.num_variables) or self.num_variables < 0:
            raise ValueError(
                f"num_variables must be an integer >= 0, got {self.num_variables!r}."
            )
        if not _is_strict_int(self.num_clauses) or self.num_clauses < 0:
            raise ValueError(
                f"num_clauses must be an integer >= 0, got {self.num_clauses!r}."
            )
        if not _is_valid_duration(self.encode_time):
            raise ValueError(
                f"encode_time must be a finite number >= 0, got {self.encode_time!r}."
            )
        if self.total_time + TIME_EPS < self.encode_time + self.solve_time:
            raise ValueError(
                f"total_time ({self.total_time}) cannot be less than "
                f"encode_time + solve_time ({self.encode_time + self.solve_time})."
            )


class PySATNQueenSolver(BaseNQueenSolver):
    """Solves the N-Queen problem using Propositional Logic and PySAT Glucose3."""

    def __init__(self, n: int) -> None:
        super().__init__(n)
        self._encoder: CNFEncoder = CNFEncoder(n)

    @property
    def name(self) -> str:
        return "PySAT (Glucose3)"

    @property
    def encoder(self) -> CNFEncoder:
        return self._encoder

    def solve(self) -> SATSolveResult:
        t_total_start = time.perf_counter()

        t_enc_start = time.perf_counter()
        clauses = self._encoder.encode()
        encode_time = time.perf_counter() - t_enc_start

        board: Optional[NQueenBoard] = None
        with Glucose3() as solver:
            solver.append_formula(clauses)
            t_solve_start = time.perf_counter()
            is_sat = bool(solver.solve())
            solve_time = time.perf_counter() - t_solve_start

            if is_sat:
                model = solver.get_model()
                if model is None:
                    raise RuntimeError("Glucose3 returned SAT without a model.")
                board = self._encoder.decode_model(model)

        total_time = time.perf_counter() - t_total_start
        return SATSolveResult(
            solver_name=self.name,
            n=self._n,
            solved=is_sat,
            board=board,
            solve_time=solve_time,
            total_time=total_time,
            num_variables=self._encoder.num_variables,
            num_clauses=len(clauses),
            encode_time=encode_time,
        )
