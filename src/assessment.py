from rules import StagePolicy

STATUS_ORDER = ["Scout", "Watch", "No coverage", "OK"]

class FieldAssessment:
    def __init__(self, field, rules, on_date, stage_policy=None):
        if not rules:
            raise ValueError("at least one rule is required")
        self._field = field
        self._rules = list(rules)
        self._on_date = on_date
        self._stage_policy = stage_policy or StagePolicy()
        self._results = [rule.evaluate(field, on_date) for rule in self._rules]

    @property
    def field(self):
        return self._field

    @property
    def on_date(self):
        return self._on_date

    @property
    def results(self):
        return list(self._results)

    @property
    def failed(self):
        return [r for r in self._results if not r.passed]

    @property
    def status(self):
        failed_statuses = [r.status for r in self.failed]
        for s in STATUS_ORDER:
            if s in failed_statuses:
                return s
        return "OK"

    @property
    def reasons(self):
        return [r.message for r in self.failed]

    @property
    def dap(self):
        return self._field.dap(self._on_date)

    @property
    def stage_risk(self):
        return self._stage_policy.risk(self.dap)

    @property
    def catch_rate(self):
        return self._field.catch_rate(self._on_date)

    def sort_key(self):
        rate = self.catch_rate if self.catch_rate is not None else 0
        return (STATUS_ORDER.index(self.status),
                self._stage_policy.rank(self.stage_risk),
                -rate)

class ScoutingPlan:
    def __init__(self, fields, rules, on_date, stage_policy=None):
        if not fields:
            raise ValueError("at least one field is required")
        self._on_date = on_date
        self._assessments = [FieldAssessment(f, rules, on_date, stage_policy) for f in fields]

    @property
    def on_date(self):
        return self._on_date

    def ranked(self):
        return sorted(self._assessments, key=lambda a: a.sort_key())

    def count_by_status(self):
        counts = {s: 0 for s in STATUS_ORDER}
        for a in self._assessments:
            counts[a.status] += 1
        return counts