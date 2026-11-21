from __future__ import annotations

from collections.abc import Sequence


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


class NQueenBoard:
    """Immutable representation of an N x N chessboard with queen placements."""

    def __init__(self, n: int, queens: Sequence[tuple[int, int]]) -> None:
        if not _is_strict_int(n) or n < 1:
            raise ValueError(f"Board size n must be an integer >= 1, got {n!r}.")

        if isinstance(queens, (str, bytes)) or not isinstance(queens, Sequence):
            raise ValueError("queens must be a sequence of (row, col) integer pairs.")

        normalized: list[tuple[int, int]] = []
        for item in queens:
            if (
                isinstance(item, (str, bytes))
                or not isinstance(item, Sequence)
                or len(item) != 2
            ):
                raise ValueError(
                    f"Each queen coordinate must be a 2-element (row, col) pair, got {item!r}."
                )
            row, col = item[0], item[1]
            if not (_is_strict_int(row) and _is_strict_int(col)):
                raise ValueError(
                    f"Queen coordinates must be strict integers, got ({row!r}, {col!r})."
                )
            normalized.append((row, col))

        self._n: int = n
        self._queens: tuple[tuple[int, int], ...] = tuple(sorted(normalized))

    @property
    def size(self) -> int:
        return self._n

    @property
    def queens(self) -> tuple[tuple[int, int], ...]:
        return self._queens

    @classmethod
    def from_column_positions(cls, col_to_row: Sequence[int]) -> NQueenBoard:
        if isinstance(col_to_row, (str, bytes)) or not isinstance(col_to_row, Sequence):
            raise ValueError("col_to_row must be a sequence of row indices.")
        n = len(col_to_row)
        queens = [(row, col) for col, row in enumerate(col_to_row)]
        return cls(n, queens)

    def _all_in_bounds(self) -> bool:
        return all(0 <= row < self._n and 0 <= col < self._n for row, col in self._queens)

    def to_column_positions(self) -> list[int]:
        if len(self._queens) != self._n:
            raise ValueError(
                f"Expected exactly {self._n} queens to convert to column positions, "
                f"got {len(self._queens)}."
            )
        if not self._all_in_bounds():
            raise ValueError("All queen coordinates must be within [0, n - 1].")

        cols = [-1] * self._n
        for row, col in self._queens:
            if cols[col] != -1:
                raise ValueError(f"Duplicate queen found in column {col}.")
            cols[col] = row
        return cols

    def to_grid(self) -> list[list[bool]]:
        if not self._all_in_bounds():
            raise ValueError("All queen coordinates must be within [0, n - 1].")
        if len(set(self._queens)) != len(self._queens):
            raise ValueError("Duplicate queen coordinates found on the same square.")

        grid = [[False] * self._n for _ in range(self._n)]
        for row, col in self._queens:
            grid[row][col] = True
        return grid

    def is_valid(self) -> bool:
        if len(self._queens) != self._n:
            return False
        if not self._all_in_bounds():
            return False

        rows = {row for row, _ in self._queens}
        cols = {col for _, col in self._queens}
        main_diags = {row - col for row, col in self._queens}
        anti_diags = {row + col for row, col in self._queens}
        return (
            len(rows) == self._n
            and len(cols) == self._n
            and len(main_diags) == self._n
            and len(anti_diags) == self._n
        )

    def count_attacking_pairs(self) -> int:
        if not self._all_in_bounds():
            raise ValueError("All queen coordinates must be within [0, n - 1].")

        attacks = 0
        count = len(self._queens)
        for i in range(count):
            r1, c1 = self._queens[i]
            for j in range(i + 1, count):
                r2, c2 = self._queens[j]
                if r1 == r2 or c1 == c2 or abs(r1 - r2) == abs(c1 - c2):
                    attacks += 1
        return attacks

    def render(self, max_display: int = 20) -> str:
        if not _is_strict_int(max_display) or max_display < 1:
            raise ValueError(
                f"max_display must be an integer >= 1, got {max_display!r}."
            )

        if not self._all_in_bounds() or len(set(self._queens)) != len(self._queens):
            return (
                f"Invalid NQueenBoard(n={self._n}, num_queens={len(self._queens)}, "
                f"queens={list(self._queens)})"
            )

        if self._n > max_display:
            preview = list(self._queens[:10])
            suffix = ", ..." if len(self._queens) > 10 else ""
            return (
                f"NQueenBoard(n={self._n}, num_queens={len(self._queens)}, "
                f"valid={self.is_valid()}, sample_queens={preview}{suffix})"
            )

        grid = self.to_grid()
        return "\n".join(
            " ".join("Q" if cell else "." for cell in row) for row in grid
        )

    def __str__(self) -> str:
        return self.render()

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, NQueenBoard):
            return NotImplemented
        return (self._n, self._queens) == (other._n, other._queens)

    def __hash__(self) -> int:
        return hash((self._n, self._queens))

    def __repr__(self) -> str:
        return f"NQueenBoard(n={self._n}, queens={list(self._queens)})"
