import sys
from pathlib import Path
from dataclasses import FrozenInstanceError
from datetime import date

import pytest
from shapely.geometry import box, Point

# Run pytest from the repository root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from spatial import Field, Trap, Inspection, LureChange  # noqa: E402
from rules import (  # noqa: E402
    RuleResult, ScoutingRule, HighCatchRule, TrapCoverageRule,
    NeighborBufferRule, StagePolicy,
)

DATES = [date(2026, 11, 3), date(2026, 11, 6), date(2026, 11, 9), date(2026, 11, 13),
         date(2026, 11, 16), date(2026, 11, 20), date(2026, 11, 23)]
CHECK = date(2026, 11, 23)


def make_trap(tid, field_id, point, lure, counts):
    t = Trap(tid, point, field_id, lure)
    t.add_lure_change(LureChange(tid, date(2026, 10, 30), lure))
    for d, c in zip(DATES, counts):
        t.add_inspection(Inspection(tid, d, c))
    return t


# Same test layout: B is 20 m from Q1, D is far, E has no trap
@pytest.fixture
def field_a():
    f = Field("A", box(0, 0, 70, 64), date(2026, 10, 26))
    f.add_trap(make_trap("Q1", "A", Point(10, 10), "Blend 19", [19, 7, 11, 11, 3, 14, 10]))
    f.add_trap(make_trap("Q4", "A", Point(10, 10), "Blend 19", [17, 3, 8, 12, 2, 7, 7]))
    f.add_trap(make_trap("Q2", "A", Point(10, 10), "Control (hexane)", [0] * 7))
    return f


@pytest.fixture
def field_b():
    return Field("B", box(30, 0, 100, 64), date(2026, 11, 8))


@pytest.fixture
def field_d():
    return Field("D", box(500, 0, 570, 64), date(2026, 10, 31))


@pytest.fixture
def field_e():
    return Field("E", box(100, 0, 170, 64), date(2026, 10, 11))


# ScoutingRule is abstract (It cannot be created, and a rule must define evaluate)
def test_scouting_rule_cannot_be_instantiated():
    with pytest.raises(TypeError):
        ScoutingRule()


def test_rule_without_evaluate_cannot_be_instantiated():
    class IncompleteRule(ScoutingRule):
        pass
    with pytest.raises(TypeError):
        IncompleteRule()


# RuleResult cannot be changed after it is made
def test_rule_result_is_frozen():
    r = RuleResult("High catch", False, "Scout", "test")
    with pytest.raises(FrozenInstanceError):
        r.status = "OK"


# HighCatchRule: Scout when field catch rate >= threshold
def test_high_catch_flags_field_a(field_a):
    r = HighCatchRule(2.0).evaluate(field_a, CHECK)
    assert r.passed is False
    assert r.status == "Scout"


def test_high_catch_passes_with_stricter_threshold(field_a):
    assert HighCatchRule(3.0).evaluate(field_a, CHECK).passed is True


def test_high_catch_passes_when_no_data(field_e):
    assert HighCatchRule(2.0).evaluate(field_e, CHECK).passed is True


def test_high_catch_rejects_bad_threshold():
    with pytest.raises(ValueError):
        HighCatchRule(0)


# TrapCoverageRule: No coverage when there is no baited trap with counts
def test_coverage_passes_for_field_a(field_a):
    assert TrapCoverageRule().evaluate(field_a, CHECK).passed is True


def test_coverage_flags_field_without_traps(field_e):
    r = TrapCoverageRule().evaluate(field_e, CHECK)
    assert r.passed is False
    assert r.status == "No coverage"


def test_coverage_flags_trap_without_counts():
    f = Field("X", box(200, 0, 270, 64), date(2026, 11, 1))
    f.add_trap(Trap("Q9", Point(210, 10), "X", "Blend 19"))
    assert TrapCoverageRule().evaluate(f, CHECK).status == "No coverage"


def test_coverage_flags_field_with_control_only():
    f = Field("Y", box(300, 0, 370, 64), date(2026, 11, 1))
    f.add_trap(make_trap("Q8", "Y", Point(310, 10), "Control (hexane)", [0] * 7))
    assert TrapCoverageRule().evaluate(f, CHECK).status == "No coverage"


# NeighborBufferRule: Watch when a high-catch trap of another field is within the buffer
def test_neighbor_flags_field_b(field_a, field_b):
    rule = NeighborBufferRule(field_a.traps, buffer_m=30, threshold=2.0)
    r = rule.evaluate(field_b, CHECK)
    assert r.passed is False
    assert r.status == "Watch"
    assert "20.0 m" in r.message


def test_neighbor_passes_far_field(field_a, field_d):
    rule = NeighborBufferRule(field_a.traps, buffer_m=30, threshold=2.0)
    assert rule.evaluate(field_d, CHECK).passed is True


def test_neighbor_skips_own_traps(field_a):
    rule = NeighborBufferRule(field_a.traps, buffer_m=30, threshold=2.0)
    assert rule.evaluate(field_a, CHECK).passed is True


def test_neighbor_smaller_buffer_clears_field_b(field_a, field_b):
    rule = NeighborBufferRule(field_a.traps, buffer_m=10, threshold=2.0)
    assert rule.evaluate(field_b, CHECK).passed is True


def test_neighbor_rejects_bad_buffer(field_a):
    with pytest.raises(ValueError):
        NeighborBufferRule(field_a.traps, buffer_m=0)


# Polymorphism (Every rule is called the same way and returns a RuleResult)
def test_all_rules_share_one_interface(field_a, field_b):
    rules = [
        HighCatchRule(2.0),
        NeighborBufferRule(field_a.traps, buffer_m=30, threshold=2.0),
        TrapCoverageRule(),
    ]
    for rule in rules:
        assert isinstance(rule, ScoutingRule)
        assert isinstance(rule.evaluate(field_b, CHECK), RuleResult)


# StagePolicy: DAP windows from the DA Bicol FAW protocol
def test_stage_policy_windows():
    sp = StagePolicy()
    assert sp.risk(-5) == "Not planted"
    assert sp.risk(3) == "Pre-emergence"
    assert sp.risk(7) == "Critical"
    assert sp.risk(14) == "Critical"
    assert sp.risk(15) == "High"
    assert sp.risk(30) == "High"
    assert sp.risk(31) == "Moderate"


def test_stage_policy_order():
    sp = StagePolicy()
    assert sp.rank("Critical") < sp.rank("High") < sp.rank("Moderate") < sp.rank("Pre-emergence")


def test_stage_policy_rejects_bad_window():
    with pytest.raises(ValueError):
        StagePolicy([(14, 7, "Critical")])