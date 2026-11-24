from collections import deque
from dataclasses import dataclass


@dataclass
class Pruning:
    cell: tuple
    removed: frozenset
    run: object


class Inference:
    name = "base"
    title = "Base"

    def __init__(self, csp):
        self.csp = csp
        self.revisions = 0

    def preprocess(self, domains):
        return self._propagate(deque(self.csp.constraints), domains)

    def after_assign(self, var, domains, assignment):
        raise NotImplementedError

    def _revise(self, run, domains, prunings):
        self.revisions += 1
        removed = self.csp.revise(run, domains)
        if removed is None:
            return False
        for cell, lost in removed.items():
            prunings.append(Pruning(cell, frozenset(lost), run))
        return True

    def _propagate(self, queue, domains):
        prunings = []
        queued = {run.index for run in queue}
        while queue:
            run = queue.popleft()
            queued.discard(run.index)
            before = len(prunings)
            if not self._revise(run, domains, prunings):
                return None
            for pruning in prunings[before:]:
                for other in self.csp.runs_of[pruning.cell]:
                    if other.index != run.index and other.index not in queued:
                        queue.append(other)
                        queued.add(other.index)
        return prunings


class NoInference(Inference):
    name = "none"
    title = "No inference"

    def preprocess(self, domains):
        return []

    def after_assign(self, var, domains, assignment):
        return []


class ForwardChecking(Inference):
    name = "fc"
    title = "Forward Checking"

    def after_assign(self, var, domains, assignment):
        prunings = []
        for run in self.csp.runs_of[var]:
            if not self._revise(run, domains, prunings):
                return None
        return prunings


class MaintainArcConsistency(Inference):
    name = "ac3"
    title = "MAC (AC-3)"

    def after_assign(self, var, domains, assignment):
        return self._propagate(deque(self.csp.runs_of[var]), domains)


INFERENCES = {cls.name: cls for cls in (NoInference, ForwardChecking, MaintainArcConsistency)}
