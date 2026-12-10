"""Derived census values computed by the server (03 census_surveys, K24). Pure."""

from decimal import Decimal


def damaged_frond_pct(fronds_observed: int, fronds_damaged: int) -> Decimal | None:
    """`fronds_damaged / fronds_observed × 100`; None when no fronds were observed."""
    if fronds_observed == 0:
        return None
    return Decimal(fronds_damaged) * 100 / Decimal(fronds_observed)


def attacked_palms_per_ha(palms_attacked: int, area_observed_ha: Decimal) -> Decimal:
    return Decimal(palms_attacked) / Decimal(area_observed_ha)
