from functools import lru_cache
from itertools import combinations

DIGITS = frozenset(range(1, 10))


@lru_cache(maxsize=None)
def sum_combinations(total, length):
    return tuple(frozenset(combo) for combo in combinations(range(1, 10), length)
                 if sum(combo) == total)


def find_matching(cells, digits, domains):
    owner = {}

    def augment(cell, seen):
        for digit in domains[cell]:
            if digit in digits and digit not in seen:
                seen.add(digit)
                if digit not in owner or augment(owner[digit], seen):
                    owner[digit] = cell
                    return True
        return False

    for cell in cells:
        if not augment(cell, set()):
            return None
    return {cell: digit for digit, cell in owner.items()}


class KakuroCSP:
    def __init__(self, board):
        self.board = board
        self.variables = list(board.white_cells)
        self.constraints = list(board.runs)
        self.runs_of = {var: [] for var in self.variables}
        for run in self.constraints:
            for cell in run.cells:
                self.runs_of[cell].append(run)
        self.neighbors = {
            var: sorted({cell for run in self.runs_of[var] for cell in run.cells} - {var})
            for var in self.variables
        }
        self.combos = {run.index: sum_combinations(run.total, len(run)) for run in self.constraints}

    def initial_domains(self, use_combinations=True):
        domains = {}
        for var in self.variables:
            allowed = set(DIGITS)
            if use_combinations:
                for run in self.runs_of[var]:
                    allowed &= set().union(*self.combos[run.index])
            domains[var] = allowed
        return domains

    def degree(self, var, assignment):
        return sum(1 for other in self.neighbors[var] if other not in assignment)

    def is_consistent(self, var, value, assignment):
        for run in self.runs_of[var]:
            values = [value]
            for cell in run.cells:
                if cell != var and cell in assignment:
                    values.append(assignment[cell])
            if len(set(values)) != len(values):
                return False
            free = len(run) - len(values)
            used = sum(values)
            unused = sorted(DIGITS - set(values))
            if used + sum(unused[:free]) > run.total:
                return False
            if used + sum(unused[len(unused) - free:]) < run.total:
                return False
        return True

    def revise(self, run, domains):
        cells = run.cells
        support = {cell: set() for cell in cells}
        for combo in self.combos[run.index]:
            if find_matching(cells, combo, domains) is None:
                continue
            for cell in cells:
                for digit in domains[cell] & combo:
                    if digit in support[cell]:
                        continue
                    rest = [other for other in cells if other != cell]
                    match = find_matching(rest, combo - {digit}, domains)
                    if match is not None:
                        support[cell].add(digit)
                        for other, other_digit in match.items():
                            support[other].add(other_digit)

        removed = {}
        for cell in cells:
            lost = domains[cell] - support[cell]
            if lost:
                removed[cell] = lost
                domains[cell] = domains[cell] & support[cell]
            if not domains[cell]:
                return None
        return removed

    def is_solution(self, assignment):
        if set(assignment) != set(self.variables):
            return False
        for run in self.constraints:
            values = [assignment[cell] for cell in run.cells]
            if len(set(values)) != len(values) or sum(values) != run.total:
                return False
        return True
