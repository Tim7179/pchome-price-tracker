"""Pipeline: fetch button data for tracked products and record price snapshots."""

from datetime import UTC, datetime

from pchome.client import PChomeClient
from pchome.db import list_tracked, record_snapshot_if_changed
from pchome.product import get_button
from prisma import Prisma

_BATCH_SIZE = 20


def _chunks(lst: list[str], n: int) -> list[list[str]]:
    return [lst[i : i + n] for i in range(0, len(lst), n)]


def refresh_tracked() -> None:
    """Fetch button data for all tracked products and record price snapshots."""
    db = Prisma()
    db.connect()
    log = db.crawllog.create(data={})
    success = 0
    errors = 0
    try:
        ids = list_tracked(db)
        if not ids:
            return
        with PChomeClient() as http:
            for chunk in _chunks(ids, _BATCH_SIZE):
                buttons = get_button(http, chunk)
                for button in buttons:
                    try:
                        record_snapshot_if_changed(db, button)
                        success += 1
                    except Exception:
                        errors += 1
    finally:
        db.crawllog.update(
            where={"id": log.id},
            data={
                "finishedAt": datetime.now(UTC),
                "successCount": success,
                "errorCount": errors,
            },
        )
        db.disconnect()
