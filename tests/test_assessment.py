import sys
from pathlib import Path
from datetime import date

import pytest
from shapely.geometry import box, Point

# Run pytest from the repository root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from spatial import Field, Trap, Inspection, LureChange  # noqa: E402
from rules import HighCatchRule, TrapCoverageRule, NeighborBufferRule, StagePolicy  # noqa: E402
from assessment import FieldAssessment, ScoutingPlan  # noqa: E402

DATES = [date(2026, 11, 3), date(2026, 11, 6), date(2026, 11, 9), date(2026, 11, 13),
         date(2026, 11, 16), date(2026, 11, 20), date(2026, 11, 23)]
CHECK = date(2026, 11, 23)


def make_trap(tid, field_id, point, lure, lure_date, dates, counts):
    t = Trap(tid, point, field_id, lure)
    t.add_lure_change(LureChange(tid, lure_date, lure))
    for d, c in zip(dates, counts):
        t.add_inspection(Inspection(tid, d, c))
    return t


# Five fields that cover every status
@pytest.fixture
def fields():
    a = Field("A", box(0, 0, 70, 64), date(2026, 10, 26))
    a.add_trap(make_trap("Q1", "A", Point(10, 10), "Blend 19", date(2026, 10, 30),
                         DATES, [19, 7, 11, 11, 3, 14, 10]))
    a.add_trap(make_trap("Q4", "A", Point(10, 10), "Blend 19", date(2026, 10, 30),
                         DATES, [17, 3, 8, 12, 2, 7, 7]))
    a.add_trap(make_trap("Q2", "A", Point(10, 10), "Control (hexane)", date(2026, 10, 30),
                         DATES, [0] * 7))

    b = Field("B", box(30, 0, 100, 64), date(2026, 11, 8))          # 20 m from Q1, no trap

    c = Field("C", box(600, 0, 670, 64), date(2026, 11, 10))        # young corn, high catch
    c.add_trap(make_trap("Q7", "C", Point(610, 10), "Blend 19", date(2026, 11, 13),
                         DATES[4:], [9, 10, 8]))

    d = Field("D", box(500, 0, 570, 64), date(2026, 10, 31))        # low catch, 40 m from Q7
    d.add_trap(make_trap("Q5", "D", Point(510, 10), "Blend 19", date(2026, 10, 30),
                         DATES, [2, 1, 2, 3, 1, 2, 2]))

    e = Field("E", box(1000, 0, 1070, 64), date(2026, 10, 11))      # no trap, far away
    return {"A": a, "B": b, "C": c, "D": d, "E": e}


@pytest.fixture
def rules(fields):
    all_traps = [t for f in fields.values() for t in f.traps]
    return [
        HighCatchRule(2.0),
        NeighborBufferRule(all_traps, buffer_m=30, threshold=2.0),
        TrapCoverageRule(),
    ]


# FieldAssessment: one status per field, from the most urgent failed rule
def test_status_scout(fields, rules):
    assert FieldAssessment(fields["A"], rules, CHECK).status == "Scout"


def test_status_ok_when_all_rules_pass(fields, rules):
    fa = FieldAssessment(fields["D"], rules, CHECK)
    assert fa.status == "OK"
    assert fa.reasons == []


def test_status_no_coverage(fields, rules):
    assert FieldAssessment(fields["E"], rules, CHECK).status == "No coverage"


def test_watch_beats_no_coverage(fields, rules):
    fa = FieldAssessment(fields["B"], rules, CHECK)
    assert len(fa.reasons) == 2
    assert fa.status == "Watch"


def test_assessment_requires_rules(fields):
    with pytest.raises(ValueError):
        FieldAssessment(fields["A"], [], CHECK)


def test_dap_and_stage(fields, rules):
    fa = FieldAssessment(fields["C"], rules, CHECK)
    assert fa.dap == 13
    assert fa.stage_risk == "Critical"


# ScoutingPlan: rank by status, then stage risk, then catch rate
def test_ranking_order(fields, rules):
    plan = ScoutingPlan(list(fields.values()), rules, CHECK)
    order = [fa.field.field_id for fa in plan.ranked()]
    assert order == ["C", "A", "B", "E", "D"]


def test_younger_corn_ranks_first(fields, rules):
    plan = ScoutingPlan([fields["A"], fields["C"]], rules, CHECK)
    first = plan.ranked()[0]
    assert first.field.field_id == "C"
    assert first.catch_rate < FieldAssessment(fields["A"], rules, CHECK).catch_rate


def test_count_by_status(fields, rules):
    plan = ScoutingPlan(list(fields.values()), rules, CHECK)
    assert plan.count_by_status() == {"Scout": 2, "Watch": 1, "No coverage": 1, "OK": 1}


def test_plan_requires_fields(rules):
    with pytest.raises(ValueError):
        ScoutingPlan([], rules, CHECK)


def test_different_stage_policy_changes_stage(fields, rules):
    wide = StagePolicy([(7, 20, "Critical"), (21, 40, "High"), (41, float("inf"), "Moderate")])
    fa = FieldAssessment(fields["B"], rules, CHECK, wide)
    assert fa.stage_risk == "Critical"