"""4.3 `census_red` (P0). Pure: inputs are the derived values the server stored for the survey (K24)."""

import uuid
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from app.rules.intents import AlertIntent, RuleSettings, as_float, fmt_dec, fmt_num, json_number


@dataclass(frozen=True)
class CensusSnapshot:
    survey_id: uuid.UUID
    cooperative_id: uuid.UUID
    block_id: uuid.UUID
    block_code: str
    surveyed_at: date
    damaged_frond_pct: Decimal | None  # None when no fronds were observed
    attacked_palms_per_ha: Decimal | None


def triggered_by(snap: CensusSnapshot, settings: RuleSettings) -> list[str]:
    """Conditions met, in a fixed order; a None value is skipped and the other one is still checked."""
    hits = []
    if snap.damaged_frond_pct is not None and snap.damaged_frond_pct >= settings.census_red_frond_pct:
        hits.append("damaged_frond_pct")
    if snap.attacked_palms_per_ha is not None and snap.attacked_palms_per_ha >= settings.census_red_palms_per_ha:
        hits.append("attacked_palms_per_ha")
    return hits


def evaluate_census_red(snap: CensusSnapshot, settings: RuleSettings, now: datetime) -> list[AlertIntent]:
    hits = triggered_by(snap, settings)
    if not hits:
        return []
    parts = []
    if "damaged_frond_pct" in hits:
        assert snap.damaged_frond_pct is not None
        parts.append(
            f"{fmt_dec(snap.damaged_frond_pct)}% pelepah segar rusak (ambang {fmt_num(settings.census_red_frond_pct)}%)"
        )
    if "attacked_palms_per_ha" in hits:
        assert snap.attacked_palms_per_ha is not None
        parts.append(
            f"{fmt_dec(snap.attacked_palms_per_ha)} pokok terserang/ha "
            f"(ambang {fmt_num(settings.census_red_palms_per_ha)})"
        )
    evidence = {
        "survey_id": str(snap.survey_id),
        "surveyed_at": snap.surveyed_at.isoformat(),
        "damaged_frond_pct": None if snap.damaged_frond_pct is None else as_float(snap.damaged_frond_pct),
        "attacked_palms_per_ha": None if snap.attacked_palms_per_ha is None else as_float(snap.attacked_palms_per_ha),
        "triggered_by": hits,
        "thresholds": {
            "census_red_frond_pct": json_number(settings.census_red_frond_pct),
            "census_red_palms_per_ha": json_number(settings.census_red_palms_per_ha),
        },
    }
    return [
        AlertIntent(
            action="raise",
            type="census_red",
            level="red",
            dedupe_key=f"census_red:{snap.block_id}",
            period_key=str(snap.survey_id),
            cooperative_id=snap.cooperative_id,
            block_id=snap.block_id,
            monitoring_point_id=None,
            device_id=None,
            title=f"Sensus blok {snap.block_code}: " + " dan ".join(parts),
            evidence=evidence,
        )
    ]
