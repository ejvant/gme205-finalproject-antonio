from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass(frozen=True)
class RuleResult:
    rule_name: str
    passed: bool
    status: str
    message: str

class ScoutingRule(ABC):
    name = "Scouting rule"
    fail_status = None

    @abstractmethod
    def evaluate(self, field, on_date):
        pass

class HighCatchRule(ScoutingRule):
    name = "High catch"
    fail_status = "Scout"

    def __init__(self, threshold=2.0):
        if threshold <= 0:
            raise ValueError("threshold must be positive")
        self._threshold = float(threshold)

    @property
    def threshold(self):
        return self._threshold

    def evaluate(self, field, on_date):
        rate = field.catch_rate(on_date)
        if rate is None:
            return RuleResult(self.name, True, "OK",
                              "no baited catch data (checked by coverage rule)")
        if rate >= self._threshold:
            return RuleResult(self.name, False, self.fail_status,
                              f"field catch rate {rate:.2f} >= {self._threshold}")
        return RuleResult(self.name, True, "OK",
                          f"field catch rate {rate:.2f} < {self._threshold}")

class TrapCoverageRule(ScoutingRule):
    name = "Trap coverage"
    fail_status = "No coverage"

    def evaluate(self, field, on_date):
        if not field.baited_traps:
            return RuleResult(self.name, False, self.fail_status,
                              "no baited trap in field")
        if field.catch_rate(on_date) is None:
            return RuleResult(self.name, False, self.fail_status,
                              "baited traps have no counts yet")
        n = len(field.baited_traps)
        return RuleResult(self.name, True, "OK",
                          f"{n} baited trap(s) with counts")

class NeighborBufferRule(ScoutingRule):
    name = "Neighbor buffer"
    fail_status = "Watch"

    def __init__(self, all_traps, buffer_m=30, threshold=2.0):
        if buffer_m <= 0:
            raise ValueError("buffer_m must be positive")
        if threshold <= 0:
            raise ValueError("threshold must be positive")
        self._traps = list(all_traps)
        self._buffer_m = float(buffer_m)
        self._threshold = float(threshold)

    @property
    def buffer_m(self):
        return self._buffer_m

    def evaluate(self, field, on_date):
        for trap in self._traps:
            if trap.field_id == field.field_id:
                continue
            if trap.is_control:
                continue
            rate = trap.catch_rate(on_date)
            if rate is None or rate < self._threshold:
                continue
            d = field.distance_to(trap)
            if d <= self._buffer_m:
                return RuleResult(self.name, False, self.fail_status,
                                  f"trap {trap.trap_id} ({rate:.2f}/day) is {d:.1f} m away")
        return RuleResult(self.name, True, "OK",
                          f"no high-catch trap from another field within {self._buffer_m:.0f} m")

class StagePolicy:
    def __init__(self, windows=None):
        if windows is None:
            windows = [
                (7, 14, "Critical"),
                (15, 30, "High"),
                (31, float("inf"), "Moderate"),
            ]
        for low, high, label in windows:
            if low > high:
                raise ValueError(f"bad window for {label}: {low} > {high}")
        self._windows = list(windows)
        self._order = [label for _, _, label in self._windows] + ["Pre-emergence", "Not planted"]

    def risk(self, dap):
        if dap < 0:
            return "Not planted"
        for low, high, label in self._windows:
            if low <= dap <= high:
                return label
        return "Pre-emergence"

    def rank(self, label):
        return self._order.index(label)