"""A12 pure rules: 4.2 `catch_yellow` from the trend (KT-01..08) and 4.5 `high_risk_period` (MR-01..08)."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from app.rules.catch import CatchHistory, SentinelWeek, WeekAverage, evaluate_catch_rising
from app.rules.high_risk import HighRiskBlock, evaluate_high_risk
from app.rules.intents import RuleSettings

COOP = uuid.UUID("c0000000-0000-4000-8000-000000000001")
BLOCK = uuid.UUID("b0000000-0000-4000-8000-000000000003")
MON_W52 = datetime(2026, 12, 21, 0, 5, tzinfo=UTC)  # the weekly run; only the weeks in the snapshot matter


def history(*avgs: float | None) -> CatchHistory:
    weeks = tuple(
        WeekAverage(week=f"2026-W{49 + i}", avg=None if a is None else Decimal(str(a))) for i, a in enumerate(avgs)
    )
    sentinels = (
        SentinelWeek("S1", "B3", Decimal(8), online=True, simulated=False),
        SentinelWeek("S2", "B4", Decimal(2), online=True, simulated=True),
        SentinelWeek("S3", "B5", Decimal(0), online=False, simulated=False),
    )
    return CatchHistory(cooperative_id=COOP, weeks=weeks, sentinels=sentinels)


@pytest.mark.parametrize(
    ("case", "avgs", "fires", "growth"),
    [
        ("KT-01", (3.0, 4.0, 5.0), True, 66.7),
        ("KT-02", (4.0, 5.0, 5.5), False, None),
        ("KT-03", (2.0, 3.0, 4.0), False, None),
        ("KT-04", (3.0, 6.0, 5.0), False, None),
        ("KT-05", (3.0, 3.0, 6.0), False, None),
        ("KT-06", (4.0, 5.0, 6.0), True, 50.0),
        ("KT-07", (0, 2.0, 5.0), True, None),
        ("KT-08", (None, 4.0, 6.0), False, None),
        ("KT-08b", (3.0, None, 6.0), False, None),
    ],
)
def test_kt_cases(case, avgs, fires, growth):
    intents = evaluate_catch_rising(history(*avgs), RuleSettings(), MON_W52)
    assert bool(intents) is fires, case
    if fires:
        (intent,) = intents
        assert (intent.type, intent.level, intent.action) == ("catch_yellow", "yellow", "raise")
        assert intent.dedupe_key == f"catch_yellow:{COOP}"
        assert intent.period_key == "2026-W51"
        assert intent.evidence["trigger"] == ["rising"]
        assert intent.evidence["weeks"] == ["2026-W49", "2026-W50", "2026-W51"]
        assert intent.evidence["growth_pct"] == growth


def test_kt01_evidence_names_the_week_w_sentinels():
    (intent,) = evaluate_catch_rising(history(3.0, 4.0, 5.0), RuleSettings(), MON_W52)
    ev = intent.evidence
    assert ev["avgs"] == [3.0, 4.0, 5.0]
    assert ev["top_point"] == "S1"
    assert ev["simulated_points"] == ["S2"]
    assert ev["offline_points"] == ["S3"]
    assert ev["low_coverage"] is False
    assert "3,0" in intent.title and "5,0" in intent.title


def test_wrong_number_of_weeks_does_not_run():
    assert evaluate_catch_rising(history(4.0, 5.0), RuleSettings(), MON_W52) == []


# ---------- 4.5 ----------


def block(felling: date, open_period: str | None = None, code: str = "B3") -> HighRiskBlock:
    return HighRiskBlock(COOP, BLOCK, code, felling, open_period)


FELLED = date(2025, 10, 15)


def run(felling: date, day: date, open_period: str | None = None):
    now = datetime(day.year, day.month, day.day, 6, 0, tzinfo=ZoneInfo("Asia/Jakarta"))  # the daily 06:00 run
    return evaluate_high_risk((block(felling, open_period),), "Asia/Jakarta", now)


@pytest.mark.parametrize(
    ("case", "day", "month_no"),
    [
        ("MR-01", date(2026, 11, 14), None),
        ("MR-02", date(2026, 11, 15), 14),
        ("MR-04", date(2027, 4, 14), 18),
        ("MR-05", date(2027, 4, 15), None),
        ("MR-06", date(2027, 9, 15), 24),
        ("mid-window", date(2027, 1, 10), 15),
    ],
)
def test_mr_raise(case, day, month_no):
    raises = [i for i in run(FELLED, day) if i.action == "raise"]
    if month_no is None:
        assert raises == [], case
        return
    (intent,) = raises
    assert (intent.type, intent.level) == ("high_risk_period", "info")
    assert intent.dedupe_key == f"high_risk_period:{BLOCK}"
    assert intent.evidence["month_no"] == month_no, case
    assert intent.block_id == BLOCK


def test_mr02_evidence_and_period_key():
    (intent,) = run(FELLED, date(2026, 11, 15))
    assert intent.period_key == "14-18"
    assert intent.evidence == {
        "window": "14-18",
        "month_no": 14,
        "felling_date": "2025-10-15",
        "starts_on": "2026-11-15",
        "ends_on": "2027-04-14",
    }


def test_mr05_closes_the_open_notice_after_the_window():
    (intent,) = run(FELLED, date(2027, 4, 15), open_period="14-18")
    assert (intent.action, intent.dedupe_key, intent.level) == ("resolve", f"high_risk_period:{BLOCK}", None)
    assert "14 Apr 2027" in (intent.resolution_note or "")


def test_open_notice_of_the_running_window_is_not_closed():
    intents = run(FELLED, date(2027, 1, 10), open_period="14-18")
    assert [i.action for i in intents] == ["raise"]


def test_mr08_end_of_month_clamp():
    jan31 = date(2025, 1, 31)
    assert run(jan31, date(2026, 2, 27)) == []
    (intent,) = run(jan31, date(2026, 2, 28))
    assert intent.evidence["month_no"] == 14
    assert intent.evidence["starts_on"] == "2026-02-28"
