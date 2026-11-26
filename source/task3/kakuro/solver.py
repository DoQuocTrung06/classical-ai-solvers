import random
import time
from dataclasses import dataclass, field

from .inference import INFERENCES

VARIABLE_ORDERS = ("static", "mrv", "mrv-degree")
VALUE_ORDERS = ("natural", "lcv")


@dataclass(frozen=True)
class SolverConfig:
    inference: str = "ac3"
    variable_order: str = "mrv-degree"
    value_order: str = "lcv"
    combo_domains: bool = True
    preprocess: bool = True

    def __post_init__(self):
        if self.inference not in INFERENCES:
            raise ValueError(f"unknown inference {self.inference!r}")
        if self.variable_order not in VARIABLE_ORDERS:
            raise ValueError(f"unknown variable order {self.variable_order!r}")
        if self.value_order not in VALUE_ORDERS:
            raise ValueError(f"unknown value order {self.value_order!r}")

    @property
    def label(self):
        parts = ["BT"]
        if self.combo_domains:
            parts.append("Combo")
        if self.preprocess and self.inference != "none":
            parts.append("AC3pre")
        if self.inference != "none":
            parts.append(self.inference.upper())
        if self.variable_order != "static":
            parts.append(self.variable_order.upper().replace("-DEGREE", "+DEG"))
        if self.value_order == "lcv":
            parts.append("LCV")
        return "+".join(parts)


@dataclass
class SolverStats:
    nodes: int = 0
    backtracks: int = 0
    pruned_values: int = 0
    revisions: int = 0
    consistency_checks: int = 0
    max_depth: int = 0
    time_ms: float = 0.0
    solved: bool = False
    limit_reached: bool = False


@dataclass
class SearchEvent:
    kind: str
    domains: dict
    assignment: dict
    cell: tuple = None
    value: int = None
    depth: int = 0
    prunings: list = field(default_factory=list)
    message: str = ""


class SearchLimitReached(Exception):
    pass


class KakuroSolver:
    def __init__(self, csp, config=None, listener=None, node_limit=None, time_limit=None,
                 seed=None):
        self.csp = csp
        self.config = config or SolverConfig()
        self.listener = listener
        self.node_limit = node_limit
        self.time_limit = time_limit
        order = list(csp.variables)
        if seed is not None:
            random.Random(seed).shuffle(order)
        self.order_index = {var: i for i, var in enumerate(order)}
        self.stats = SolverStats()
        self.solutions = []

    def solve(self):
        solutions = self.search(max_solutions=1)
        return solutions[0] if solutions else None

    def count_solutions(self, limit=2):
        return len(self.search(max_solutions=limit))

    def search(self, max_solutions=1):
        self.stats = SolverStats()
        self.solutions = []
        self.max_solutions = max_solutions
        self.inference = INFERENCES[self.config.inference](self.csp)
        self._started = time.perf_counter()

        domains = self.csp.initial_domains(self.config.combo_domains)
        self._emit("init", domains, {}, message="Initial domains from sum combinations"
                   if self.config.combo_domains else "Initial domains 1..9")
        try:
            prunings = self.inference.preprocess(domains) if self.config.preprocess else []
            if prunings is None:
                self._emit("failed", domains, {}, message="Initial propagation emptied a domain")
            else:
                if prunings:
                    self._record_prunings(prunings)
                    self._emit("propagate", domains, {}, prunings=prunings,
                               message=f"Initial propagation removed {self._count(prunings)} values")
                self._backtrack({}, domains, 0)
        except SearchLimitReached:
            self.stats.limit_reached = True

        self.stats.revisions = self.inference.revisions
        self.stats.time_ms = (time.perf_counter() - self._started) * 1000
        self.stats.solved = bool(self.solutions)
        if not self.solutions and not self.stats.limit_reached:
            self._emit("failed", domains, {}, message="No solution exists")
        return list(self.solutions)

    def _backtrack(self, assignment, domains, depth):
        if len(assignment) == len(self.csp.variables):
            solution = dict(assignment)
            if not self.csp.is_solution(solution):
                raise RuntimeError("search produced an invalid assignment")
            self.solutions.append(solution)
            self._emit("solved", domains, assignment, depth=depth, message="Solution found")
            return len(self.solutions) >= self.max_solutions

        var = self._select_variable(assignment, domains)
        self._emit("select", domains, assignment, cell=var, depth=depth,
                   message=f"Select {var} with domain {sorted(domains[var])}")

        for value in self._order_values(var, assignment, domains):
            self._check_limits()
            if self.config.inference == "none":
                self.stats.consistency_checks += 1
                if not self.csp.is_consistent(var, value, assignment):
                    continue

            self.stats.nodes += 1
            self.stats.max_depth = max(self.stats.max_depth, depth + 1)
            assignment[var] = value
            local = {cell: set(values) for cell, values in domains.items()}
            local[var] = {value}
            self._emit("assign", local, assignment, cell=var, value=value, depth=depth + 1,
                       message=f"Try {var} = {value}")

            prunings = self.inference.after_assign(var, local, assignment)
            if prunings is None:
                self._emit("wipeout", local, assignment, cell=var, value=value, depth=depth + 1,
                           message=f"{var} = {value} empties a domain")
            else:
                if prunings:
                    self._record_prunings(prunings)
                    self._emit("propagate", local, assignment, cell=var, value=value,
                               depth=depth + 1, prunings=prunings,
                               message=f"Propagation removed {self._count(prunings)} values")
                if self._backtrack(assignment, local, depth + 1):
                    return True

            del assignment[var]
            self.stats.backtracks += 1
            self._emit("backtrack", domains, assignment, cell=var, value=value, depth=depth,
                       message=f"Undo {var} = {value}")
        return False

    def _select_variable(self, assignment, domains):
        unassigned = [var for var in self.csp.variables if var not in assignment]
        mode = self.config.variable_order
        if mode == "static":
            return min(unassigned, key=self.order_index.__getitem__)
        if mode == "mrv":
            return min(unassigned, key=lambda v: (len(domains[v]), self.order_index[v]))
        return min(unassigned, key=lambda v: (len(domains[v]),
                                              -self.csp.degree(v, assignment),
                                              self.order_index[v]))

    def _order_values(self, var, assignment, domains):
        values = sorted(domains[var])
        if self.config.value_order == "natural" or len(values) < 2:
            return values
        return sorted(values, key=lambda value: (self._constraining_cost(var, value, domains), value))

    def _constraining_cost(self, var, value, domains):
        trial = {cell: set(domains[cell]) for cell in self.csp.neighbors[var]}
        trial[var] = {value}
        before = sum(len(trial[cell]) for cell in self.csp.neighbors[var])
        for run in self.csp.runs_of[var]:
            if self.csp.revise(run, trial) is None:
                return float("inf")
        return before - sum(len(trial[cell]) for cell in self.csp.neighbors[var])

    def _check_limits(self):
        if self.node_limit is not None and self.stats.nodes >= self.node_limit:
            raise SearchLimitReached
        if self.time_limit is not None and time.perf_counter() - self._started > self.time_limit:
            raise SearchLimitReached

    def _record_prunings(self, prunings):
        self.stats.pruned_values += self._count(prunings)

    @staticmethod
    def _count(prunings):
        return sum(len(p.removed) for p in prunings)

    def _emit(self, kind, domains, assignment, **info):
        if self.listener is not None:
            self.listener(SearchEvent(kind, domains, assignment, **info))
