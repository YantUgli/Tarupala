"""Table 04 §9 groups KL, CR, GB and MR on the pure rule functions, compared with fixtures/tools/rules_ref.py.

Rows whose outcome depends on stored alerts (KL-05..08, CR-05..08, GB-04/06/07 levels kept) are checked here
for the intent the rule produces and again in test_alert_applier.py for what the applier does with it.
"""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from app.rules import high_risk
from app.rules.catch import CatchSnapshot, SentinelWeek, evaluate_catch_level
from app.rules.census_red import CensusSnapshot, evaluate_census_red
from app.rules.intents import RuleSettings, fmt_dec, fmt_num, iso_week, week_bounds
from app.rules.peat import PeatReading, PeatSnapshot, evaluate_peat
from app.spec import load_templates
from tests.rules_ref import rules_ref

COOP = uuid.UUID("c0000000-0000-4000-8000-000000000001")
B3 = uuid.UUID("b0000000-0000-4000-8000-000000000003")
G1 = uuid.UUID("50000000-0000-4000-8000-000000000021")
NOW = datetime(2026, 12, 16, 2, 12, 31, tzinfo=UTC)  # Wed 16 Dec 2026 09:12:31 WIB, week 2026-W51
S = RuleSettings()


def test_default_rule_settings_match_the_reference():
    ref = rules_ref().DEF
    assert S.catch_yellow_per_trap_week == ref["catch_yellow_per_trap_week"]
    assert S.census_red_frond_pct == ref["census_red_frond_pct"]
    assert S.census_red_palms_per_ha == ref["census_red_palms_per_ha"]
    assert S.peat_max_depth_cm == ref["peat_max_depth_cm"]
    assert S.peat_warning_margin_cm == ref["peat_warning_margin_cm"]
    assert S.peat_confirm_readings == ref["peat_confirm_readings"]


# ---------- 9a KL ----------

ALL_ON = (True, True, True, True)
SIM = (False, True, True, True)  # S1 physical, S2–S4 simulated


def catch_snap(values, online=ALL_ON, simulated=SIM) -> CatchSnapshot:
    return CatchSnapshot(
        cooperative_id=COOP,
        timezone="Asia/Jakarta",
        sentinels=tuple(
            SentinelWeek(
                code=f"S{i + 1}",
                block_code="B3" if i == 0 else f"B{i + 3}",
                catch=Decimal(values[i]),
                online=online[i],
                simulated=simulated[i],
            )
            for i in range(4)
        ),
    )


def ref_catch(values, online=ALL_ON, simulated=SIM):
    return rules_ref().catch_level(
        [
            dict(code=f"S{i + 1}", block="B3" if i == 0 else f"B{i + 3}", wtd=values[i], online=online[i],
                 simulated=simulated[i])
            for i in range(4)
        ]
    )  # fmt: skip


KL = [
    pytest.param([13, 9, 10, 9], ALL_ON, id="KL-01 S1 13 -> yellow 10.25"),
    pytest.param([12, 9, 10, 9], ALL_ON, id="KL-02 exactly 10.0 -> nothing"),
    pytest.param([11, 0, 0, 0], ALL_ON, id="KL-03 2.75 -> nothing"),
    pytest.param([11, 0, 0, 0], (True, False, False, False), id="KL-04 one sentinel online -> low coverage"),
    pytest.param([0, 0, 0, 0], (False, False, False, False), id="denominator 0 -> rule does not run"),
    pytest.param([14, 13, 12, 13], ALL_ON, id="KL-05/07 average 13 still above -> yellow intent"),
]


@pytest.mark.parametrize(("values", "online"), KL)
def test_catch_level_matches_reference(values, online):
    got = evaluate_catch_level(catch_snap(values, online), S, NOW)
    ref = ref_catch(values, online)
    if ref is None:
        assert got == []
        return
    (intent,) = got
    ev = intent.evidence
    assert (intent.level, ev["avg_per_trap"], ev["top_point"], ev["low_coverage"]) == (
        ref["level"], ref["avg"], ref["top"], ref["low_coverage"])  # fmt: skip
    assert ev["offline_points"] == ref["offline"]
    assert ev["simulated_points"] == ref["simulated"]
    assert intent.dedupe_key == f"catch_yellow:{COOP}"
    assert intent.period_key == "2026-W51"
    assert (intent.block_id, intent.monitoring_point_id) == (None, None)


def test_kl01_evidence_and_title_are_exactly_the_contract_shape():
    (intent,) = evaluate_catch_level(catch_snap([13, 9, 10, 9]), S, NOW)
    assert intent.title == "Rata-rata tangkapan 10,3 ekor/perangkap; tertinggi S1 blok B3 (13)"
    assert intent.evidence == {
        "trigger": ["level"],
        "week": "2026-W51",
        "avg_per_trap": 10.25,
        "thresholds": {"catch_yellow_per_trap_week": 10},
        "points": [
            {"code": "S1", "block": "B3", "catch": 13, "simulated": False},
            {"code": "S2", "block": "B4", "catch": 9, "simulated": True},
            {"code": "S3", "block": "B5", "catch": 10, "simulated": True},
            {"code": "S4", "block": "B6", "catch": 9, "simulated": True},
        ],
        "top_point": "S1",
        "simulated_points": ["S2", "S3", "S4"],
        "offline_points": [],
        "low_coverage": False,
    }


def test_kl04_offline_points_and_low_coverage():
    (intent,) = evaluate_catch_level(catch_snap([11, 0, 0, 0], (True, False, False, False)), S, NOW)
    assert intent.evidence["avg_per_trap"] == 11.0
    assert intent.evidence["offline_points"] == ["S2", "S3", "S4"]
    assert intent.evidence["simulated_points"] == []  # only counted sentinels
    assert intent.evidence["low_coverage"] is True


def test_kl08_next_week_gets_its_own_period_key():
    (intent,) = evaluate_catch_level(catch_snap([13, 9, 10, 9]), S, datetime(2026, 12, 21, 1, 0, tzinfo=UTC))
    assert intent.period_key == "2026-W52"


@pytest.mark.parametrize(
    ("utc", "week"),
    [
        (datetime(2026, 12, 13, 16, 59, tzinfo=UTC), "2026-W50"),  # Sun 23:59 WIB
        (datetime(2026, 12, 13, 17, 0, tzinfo=UTC), "2026-W51"),  # Mon 00:00 WIB
        (datetime(2026, 12, 20, 16, 59, tzinfo=UTC), "2026-W51"),
        (datetime(2027, 1, 11, 3, 0, tzinfo=UTC), "2027-W02"),
    ],
)
def test_iso_week_in_cooperative_timezone(utc, week):
    assert iso_week(utc, "Asia/Jakarta") == week
    assert week == rules_ref().iso_week(utc.astimezone(rules_ref().TZ).date())


def test_week_bounds_are_local_monday_midnight():
    start, end = week_bounds(NOW, "Asia/Jakarta")
    assert (start, end) == (datetime(2026, 12, 13, 17, 0, tzinfo=UTC), datetime(2026, 12, 20, 17, 0, tzinfo=UTC))


# ---------- 9c CR ----------


def census_snap(frond, palms) -> CensusSnapshot:
    return CensusSnapshot(
        survey_id=uuid.UUID("e0000000-0000-4000-8000-000000000001"),
        cooperative_id=COOP,
        block_id=B3,
        block_code="B3",
        surveyed_at=date(2026, 12, 16),
        damaged_frond_pct=None if frond is None else Decimal(str(frond)),
        attacked_palms_per_ha=None if palms is None else Decimal(str(palms)),
    )


CR = [
    pytest.param(6.0, 2.0, id="CR-01 fronds"),
    pytest.param(4.9, 5.0, id="CR-02 palms at the limit"),
    pytest.param(4.9, 4.9, id="CR-03 below both"),
    pytest.param(None, 6 / 1.0, id="CR-04 fronds not observed, 6 palms on 1 ha"),
    pytest.param(7.0, 0.0, id="CR-05/06 new survey 7.0%"),
    pytest.param(6.0, 6.0, id="both conditions"),
]


@pytest.mark.parametrize(("frond", "palms"), CR)
def test_census_red_matches_reference(frond, palms):
    got = evaluate_census_red(census_snap(frond, palms), S, NOW)
    ref = rules_ref().census_red(frond, palms)
    if ref is None:
        assert got == []
        return
    (intent,) = got
    assert (intent.level, intent.evidence["triggered_by"]) == (ref["level"], ref["triggered_by"])
    assert intent.dedupe_key == f"census_red:{B3}"
    assert intent.period_key == "e0000000-0000-4000-8000-000000000001"


def test_cr04_evidence_and_title_match_contract():
    (intent,) = evaluate_census_red(census_snap(None, 6), S, NOW)
    assert intent.title == "Sensus blok B3: 6,0 pokok terserang/ha (ambang 5)"
    assert intent.evidence == {
        "survey_id": "e0000000-0000-4000-8000-000000000001",
        "surveyed_at": "2026-12-16",
        "damaged_frond_pct": None,
        "attacked_palms_per_ha": 6.0,
        "triggered_by": ["attacked_palms_per_ha"],
        "thresholds": {"census_red_frond_pct": 5, "census_red_palms_per_ha": 5},
    }


def test_census_title_with_both_conditions():
    (intent,) = evaluate_census_red(census_snap(6.0, 6.0), S, NOW)
    assert intent.title == "Sensus blok B3: 6,0% pelepah segar rusak (ambang 5%) dan 6,0 pokok terserang/ha (ambang 5)"


# ---------- 9d GB ----------

T0 = datetime(2026, 12, 16, 2, 20, 5, tzinfo=UTC)


def peat_snap(depths, *, open_alert=False, had_alert=False, after=None) -> PeatSnapshot:
    return PeatSnapshot(
        cooperative_id=COOP,
        block_id=B3,
        monitoring_point_id=G1,
        point_code="G1",
        readings=tuple(
            PeatReading(measured_at=T0 + timedelta(seconds=5 * i), depth_cm=Decimal(str(d)))
            for i, d in enumerate(depths)
        ),
        has_open_alert=open_alert,
        had_alert=had_alert,
        min_depth_since_last_alert=None if not after else Decimal(str(min(after))),
    )


GB = [
    # id, last two readings, open alert, previous closed alert, readings after its last trigger
    pytest.param([30, 36], False, False, None, id="GB-01 one reading above the line"),
    pytest.param([36, 37], False, False, None, id="GB-02 yellow"),
    pytest.param([38, 42], False, False, None, id="GB-03 one still near_limit -> yellow"),
    pytest.param([41, 42], True, True, None, id="GB-04 yellow open -> red intent (escalation)"),
    pytest.param([41, 43], False, False, None, id="GB-05 red at once"),
    pytest.param([45, 46], True, True, None, id="GB-06 red open -> red intent"),
    pytest.param([36, 37], True, True, None, id="GB-07 red open -> yellow intent (level kept by applier)"),
    pytest.param([44, 45], False, True, [44, 45], id="GB-08 closed, no safe reading -> not armed"),
    pytest.param([36, 37], False, True, [30, 36, 37], id="GB-09 closed, safe 30 in between -> yellow"),
    pytest.param([35, 35], False, False, None, id="GB-10 line 35 included"),
    pytest.param([40, 40], False, False, None, id="GB-11 red needs > 40"),
    pytest.param([-5, -3], False, False, None, id="GB-12 flooded"),
]


@pytest.mark.parametrize(("depths", "open_alert", "had_alert", "after"), GB)
def test_peat_matches_reference(depths, open_alert, had_alert, after):
    ref = rules_ref()
    got = evaluate_peat(peat_snap(depths, open_alert=open_alert, had_alert=had_alert, after=after), S, NOW)
    expected = ref.peat(depths)
    if expected is not None and not open_alert:
        armed = ref.peat_armed(1 if had_alert else None, after or [])
        expected = expected if armed else None
    if expected is None:
        assert got == []
        return
    (intent,) = got
    assert intent.level == expected["level"]
    assert intent.dedupe_key == f"peat_water_low:{G1}"
    assert intent.period_key is None


def test_gb02_evidence_and_title_match_contract():
    (intent,) = evaluate_peat(peat_snap([36, 37]), S, NOW)
    assert intent.title == "Muka air G1 37 cm di bawah permukaan, mendekati batas 40 cm"
    assert intent.evidence == {
        "readings": [
            {"measured_at": "2026-12-16T02:20:05Z", "depth_cm": 36.0},
            {"measured_at": "2026-12-16T02:20:10Z", "depth_cm": 37.0},
        ],
        "zone": "near_limit",
        "thresholds": {"peat_max_depth_cm": 40, "peat_warning_margin_cm": 5, "peat_confirm_readings": 2},
    }
    assert (intent.block_id, intent.monitoring_point_id) == (B3, G1)


def test_peat_red_title_and_simulated_marker():
    snap = peat_snap([41, 42])
    snap = PeatSnapshot(**{**snap.__dict__, "simulated": True})
    (intent,) = evaluate_peat(snap, S, NOW)
    assert intent.title == "Muka air G1 42 cm di bawah permukaan, melewati batas 40 cm"
    assert intent.evidence["zone"] == "over_limit"
    assert intent.evidence["simulated_points"] == ["G1"]


def test_peat_needs_enough_readings():
    assert evaluate_peat(peat_snap([42]), S, NOW) == []


# ---------- 9e MR (rules/high_risk.py from A02) ----------

F = date(2025, 10, 15)
MR = [
    pytest.param(F, date(2026, 11, 14), id="MR-01 day before"),
    pytest.param(F, date(2026, 11, 15), id="MR-02 window 14-18 month 14"),
    pytest.param(F, date(2026, 11, 16), id="MR-03 still the same window (period_key 14-18)"),
    pytest.param(F, date(2027, 4, 14), id="MR-04 last day, month 18"),
    pytest.param(F, date(2027, 4, 15), id="MR-05 out of the window"),
    pytest.param(F, date(2027, 9, 15), id="MR-06 window 24-28 month 24"),
    pytest.param(F, date(2027, 1, 10), id="MR-07 registered mid-window, month 15"),
    pytest.param(date(2025, 1, 31), date(2026, 2, 27), id="MR-08 31 Jan + 13 months, day before"),
    pytest.param(date(2025, 1, 31), date(2026, 2, 28), id="MR-08 31 Jan + 13 months = 28 Feb"),
]


@pytest.mark.parametrize(("felling", "today"), MR)
def test_high_risk_window_matches_reference(felling, today):
    got = high_risk.current_window(felling, today)
    ref = rules_ref().high_risk(felling, today)
    if ref is None:
        assert got is None
        return
    assert got is not None
    assert (got.window, got.month_no, got.starts_on) == (ref["window"], ref["month_no"], ref["start"])
    assert got.ends_on == ref["end"] - timedelta(days=1)


def test_mr_window_dates_of_the_example():
    got = high_risk.current_window(F, date(2026, 11, 15))
    assert got is not None
    assert (got.starts_on, got.ends_on) == (date(2026, 11, 15), date(2027, 4, 14))


# ---------- title numbers = message numbers ----------


@pytest.mark.parametrize("value", [10.25, 10.35, 12.5, 6.0, 0.05, 37, 37.5, Decimal("10.249"), -3])
def test_title_number_format_matches_whatsapp_templates(value):
    t = load_templates()
    assert fmt_dec(value) == t.fmt_dec(value)
    assert fmt_num(value) == t.fmt_num(value)
