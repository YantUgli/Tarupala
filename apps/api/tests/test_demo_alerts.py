"""End to end of demo steps 2, 3 and 5 (04 §8b) on the fixture loaded at T, compared with the contract examples.

Reset 16 Dec 2026 08:55 WIB -> TRP-D01 baseline + 13 objects in S1 -> exactly one catch Yellow whose title,
evidence and message equal AlertDetailCatchYellow; G1 36/37 cm -> AlertDetailPeatYellow, then 41/42 -> Red;
the CensusSurveyDemo survey -> AlertDetailCensusRed.
"""

import uuid
from datetime import timedelta

from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker

from app.models.enums import AlertType, NotificationStatus
from app.senders import PreviewSender
from app.services import evaluation
from app.services.message_queue import process_queue
from tests.alert_helpers import (
    alerts,
    census_row,
    contract_example,
    demo_board,
    notifications,
    stable_alert,
    stable_example,
)
from tests.conftest import T
from tests.demo_helpers import catch_this_week

RECIPIENTS = {  # fixture recipients subscribed to alert_yellow_red with opt-in (05 §4); the field officer is not
    "9a000000-0000-4000-8000-000000000001",
    "9a000000-0000-4000-8000-000000000002",
    "9a000000-0000-4000-8000-000000000003",
}


def send_all(engine: Engine, now) -> list[str]:
    with sessionmaker(bind=engine)() as session:
        return process_queue(session, PreviewSender(), now).sent


def test_step2_thirteen_objects_raise_one_catch_yellow_equal_to_the_contract(engine):
    board = demo_board(engine)
    board.baseline()
    board.drop(12)
    assert catch_this_week(engine, board.clock.now)["S1"] == 12
    assert alerts(engine) == []  # exactly 10.0 is not above the threshold (KL-02)
    assert notifications(engine) == []

    board.drop(1)  # the 13th object
    example = contract_example("AlertDetailCatchYellow")
    (alert,) = alerts(engine)
    assert stable_alert(alert) == stable_example(example)
    assert alert.evidence == example["evidence"]
    assert alert.latest_evidence == alert.evidence  # 04 §5b: same at creation
    assert example["latest_evidence"].items() <= alert.latest_evidence.items()
    assert alert.opened_at == alert.last_triggered_at == board.clock.now

    queued = notifications(engine, alert.id)
    assert {str(n.recipient_id) for n in queued} == RECIPIENTS
    sample = example["notifications"][0]
    for n in queued:
        assert n.status == NotificationStatus.QUEUED
        assert n.next_attempt_at == board.clock.now  # demo_mode: no quiet hours
        assert (n.message_type, n.template_name, n.rendered_text) == (
            sample["message_type"], sample["template_name"], sample["rendered_text"])  # fmt: skip
        assert n.variables["sumber"] == "sebagian simulasi (peragaan)"  # PN-06, K9

    # The 14th object raises the average to 10.5: the open Yellow is only updated, no new message (KL-05).
    board.drop(1)
    (again,) = alerts(engine)
    assert again.id == alert.id
    assert again.trigger_count == 2
    assert again.latest_evidence["avg_per_trap"] == 10.5
    assert again.evidence["avg_per_trap"] == 10.25
    assert again.last_triggered_at == board.clock.now
    assert len(notifications(engine)) == 3

    sent = send_all(engine, board.clock.now)
    assert len(sent) == 3
    for n in notifications(engine):
        assert (n.status, n.channel.value, n.attempt_count, n.error) == (NotificationStatus.SENT, "preview", 1, None)
        assert n.sent_at == board.clock.now


def test_step5_peat_yellow_equals_the_contract_then_escalates_to_red_with_a_new_message(engine):
    board = demo_board(engine)
    board.depth(36)  # with the fixture's last 29.5 cm: only one reading above the line (GB-01)
    assert alerts(engine) == []
    board.depth(37)

    example = contract_example("AlertDetailPeatYellow")
    (alert,) = alerts(engine)
    assert stable_alert(alert) == stable_example(example)
    assert [r["depth_cm"] for r in alert.evidence["readings"]] == [36.0, 37.0]
    without_times = {k: v for k, v in alert.evidence.items() if k != "readings"}
    assert without_times == {k: v for k, v in example["evidence"].items() if k != "readings"}
    yellow = notifications(engine, alert.id)
    assert len(yellow) == 3
    assert {n.rendered_text for n in yellow} == {example["notifications"][0]["rendered_text"]}

    board.depth(41)  # 37, 41: still yellow -> update only
    board.depth(42)  # 41, 42: red -> escalate (GB-04)
    (red,) = alerts(engine)
    assert red.id == alert.id
    assert (red.level.value, red.trigger_count) == ("red", 3)
    assert red.escalated_at == board.clock.now
    assert red.title == "Muka air G1 42 cm di bawah permukaan, melewati batas 40 cm"
    assert red.evidence == alert.evidence  # numbers at creation stay
    assert red.latest_evidence["zone"] == "over_limit"
    messages = notifications(engine, alert.id)
    assert len(messages) == 6
    assert {n.rendered_text for n in messages[3:]} == {
        "Tarupala – PERINGATAN MERAH. Muka air gambut di sumur pantau G1 blok B3 berada 42 cm di bawah permukaan, "
        "melewati batas 40 cm (PP 57/2016). Mohon periksa sekat kanal dan pintu air di sekitarnya. "
        "Sumber data: sensor lapangan. Rincian di dasbor Tarupala."  # 1.0.4 (K49): peat names its source
    }

    board.depth(36)
    board.depth(37)  # GB-07: red stays red, no message
    (still,) = alerts(engine)
    assert (still.level.value, still.trigger_count) == ("red", 5)
    assert len(notifications(engine)) == 6


def test_step3_census_demo_survey_raises_red_equal_to_the_contract(engine):
    demo_board(engine)
    example = contract_example("AlertDetailCensusRed")
    survey = contract_example("CensusSurveyDemo")
    now = T + timedelta(minutes=19, seconds=2)
    with sessionmaker(bind=engine)() as session, session.begin():
        session.add(census_row(survey_id=uuid.UUID(survey["id"]), palms_attacked=survey["palms_attacked"], now=now))
        session.flush()
        evaluation.on_census_stored(session, survey_id=uuid.UUID(survey["id"]), now=now)

    (alert,) = alerts(engine)
    assert stable_alert(alert) == stable_example(example)
    assert alert.evidence == example["evidence"]
    assert alert.latest_evidence == example["latest_evidence"]
    messages = notifications(engine, alert.id)
    assert len(messages) == 3
    assert {n.rendered_text for n in messages} == {example["notifications"][0]["rendered_text"]}


def test_history_replay_still_runs_with_rules_off(engine):
    """The reset replays 9 weeks of history (week -1 averages 12.5) without creating alerts or messages."""
    demo_board(engine)
    assert alerts(engine) == []
    assert notifications(engine) == []
    assert {a.type for a in alerts(engine, new_only=False)} == {AlertType.CATCH_YELLOW, AlertType.HIGH_RISK_PERIOD}
