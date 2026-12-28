import sys
from pathlib import Path
from datetime import date

import pytest
from shapely.geometry import box, Point

# Run pytest from the repository root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from spatial import Field, Trap, Inspection, LureChange  # noqa: E402

DATES = [date(2026, 11, 3), date(2026, 11, 6), date(2026, 11, 9), date(2026, 11, 13),
         date(2026, 11, 16), date(2026, 11, 20), date(2026, 11, 23)]
CHECK = date(2026, 11, 23)


# Builds a trap with the real lure dates (Oct 30, Nov 13) and counts (Nov 3-23)
def make_trap(tid, lure, counts):
    t = Trap(tid, Point(10, 10), "A", lure)
    t.add_lure_change(LureChange(tid, date(2026, 10, 30), lure))
    t.add_lure_change(LureChange(tid, date(2026, 11, 13), lure))
    for d, c in zip(DATES, counts):
        t.add_inspection(Inspection(tid, d, c))
    return t


# Test data based on the real counts (real counts, Field A)
@pytest.fixture
def field_a():
    return Field("A", box(0, 0, 70, 64), date(2026, 10, 26))


@pytest.fixture
def q1():
    return make_trap("Q1", "Blend 19", [19, 7, 11, 11, 3, 14, 10])


@pytest.fixture
def q4():
    return make_trap("Q4", "Blend 19", [17, 3, 8, 12, 2, 7, 7])


@pytest.fixture
def q2_control():
    return make_trap("Q2", "Control (hexane)", [0, 0, 0, 0, 0, 0, 0])


# Field rejects a missing ID or a plant date that is not a date
def test_field_rejects_missing_id():
    with pytest.raises(ValueError):
        Field("", box(0, 0, 70, 64), date(2026, 10, 26))


def test_field_rejects_text_plant_date():
    with pytest.raises(ValueError):
        Field("A", box(0, 0, 70, 64), "2026-10-26")


def test_field_id_is_read_only(field_a):
    with pytest.raises(AttributeError):
        field_a.field_id = "B"


# Field computes area and DAP from stored facts
def test_area_ha(field_a):
    assert field_a.area_ha == pytest.approx(70 * 64 / 10_000)


def test_dap(field_a):
    assert field_a.dap(CHECK) == 28


# Inspection: catch per day = count / days since previous
def test_catch_per_day():
    i = Inspection("Q1", date(2026, 11, 3), 19)
    assert i.catch_per_day(date(2026, 10, 30)) == 19 / 4


def test_inspection_rejects_negative_count():
    with pytest.raises(ValueError):
        Inspection("Q1", date(2026, 11, 3), -5)


def test_previous_date_must_be_earlier():
    i = Inspection("Q1", date(2026, 11, 3), 19)
    with pytest.raises(ValueError):
        i.catch_per_day(date(2026, 11, 6))


# Trap validates its geometry and its inspections
def test_trap_rejects_polygon():
    with pytest.raises(ValueError):
        Trap("Q1", box(0, 0, 1, 1), "A", "Blend 19")


def test_trap_rejects_other_traps_inspection(q1):
    with pytest.raises(ValueError):
        q1.add_inspection(Inspection("Q2", date(2026, 11, 26), 5))


# Trap computes rates exactly as done manually
def test_daily_rates_by_hand(q1):
    expected = [19/4, 7/3, 11/3, 11/4, 3/3, 14/4, 10/3]
    assert q1.daily_rates(CHECK) == pytest.approx(expected)


def test_trap_catch_rate_is_mean_of_last_two(q1):
    assert q1.catch_rate(CHECK) == pytest.approx((14/4 + 10/3) / 2)


def test_catch_rate_ignores_later_counts(q1):
    assert q1.catch_rate(date(2026, 11, 16)) == pytest.approx((11/4 + 3/3) / 2)


def test_trap_without_counts_gives_none():
    t = Trap("Q9", Point(10, 10), "A", "Blend 19")
    assert t.catch_rate(CHECK) is None


def test_lure_age(q1):
    assert q1.lure_age(date(2026, 11, 12)) == 13
    assert q1.lure_age(CHECK) == 10


def test_is_control(q1, q2_control):
    assert q1.is_control is False
    assert q2_control.is_control is True


# Field has Traps: field rate uses baited traps only
def test_field_rate_uses_baited_traps_only(field_a, q1, q4, q2_control):
    for t in (q1, q4, q2_control):
        field_a.add_trap(t)
    expected = ((14/4 + 10/3) / 2 + (7/4 + 7/3) / 2) / 2
    assert field_a.catch_rate(CHECK) == pytest.approx(expected)


def test_field_rejects_trap_from_other_field(field_a):
    with pytest.raises(ValueError):
        field_a.add_trap(Trap("Q7", Point(10, 10), "C", "Blend 19"))