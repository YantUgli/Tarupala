"""Rule evaluation entry points (04 §6). A03 only provides the hook; the rules and the applier come in A04."""

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy.orm import Session

from app.models import Reading


def on_readings_stored(
    session: Session,
    *,
    cooperative_id: uuid.UUID,
    monitoring_point_ids: Sequence[uuid.UUID],
    readings: Sequence[Reading],
    now: datetime,
) -> None:
    """Called by the ingest service after `readings` are flushed, inside the same transaction (02 §6 step 8).

    `monitoring_point_ids` are the affected points (no duplicates, payload order); `now` is the receive time.
    A04 runs 4.1 (catch), 4.4 (peat), 4.6 (rain) and the 4.9 resolve here and queues notifications in this
    transaction. Intentionally a no-op in A03.
    """
    return None
