"""Pipeline: fetch button data for tracked products and record price snapshots."""

from pchome.client import PChomeClient
from pchome.db import list_tracked, record_snapshot_if_changed
from pchome.product import get_button
from prisma import Prisma


def refresh_tracked() -> None:
    """Fetch button data for all tracked products and record price snapshots."""
    db = Prisma()
    db.connect()
    try:
        ids = list_tracked(db)
        if not ids:
            return
        with PChomeClient() as http:
            buttons = get_button(http, ids)
            for button in buttons:
                record_snapshot_if_changed(db, button)
    finally:
        db.disconnect()
