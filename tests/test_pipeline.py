"""Integration tests for Phase 3 pipeline: db.py and pipeline.py.

These tests run against the real test database (pchome_test).
They are written TDD-style: they will FAIL until db.py is implemented.
"""

import os

import httpx
import pytest
import respx
from dotenv import load_dotenv
from prisma import Prisma

from pchome.db import add_to_tracked, list_tracked, record_snapshot_if_changed, upsert_product
from pchome.models import ProductButton, ProductSummary

# Load .env so TEST_DATABASE_URL is available
load_dotenv()


@pytest.fixture
def db_client():
    """Connect to test DB, truncate all tables, yield client, disconnect."""
    test_url = os.environ.get("TEST_DATABASE_URL")
    assert test_url, "TEST_DATABASE_URL must be set in .env"

    # Point Prisma at the test database
    os.environ["DATABASE_URL"] = test_url

    client = Prisma()
    client.connect()

    # Truncate in FK-safe order (children before parents)
    client.execute_raw('TRUNCATE TABLE "PriceAlert" CASCADE')
    client.execute_raw('TRUNCATE TABLE "PriceSnapshot" CASCADE')
    client.execute_raw('TRUNCATE TABLE "TrackedProduct" CASCADE')
    client.execute_raw('TRUNCATE TABLE "UpcomingProduct" CASCADE')
    client.execute_raw('TRUNCATE TABLE "Product" CASCADE')
    client.execute_raw('TRUNCATE TABLE "CrawlLog" CASCADE')

    yield client

    client.disconnect()


def test_upsert_product_creates_and_updates(db_client: Prisma) -> None:
    """upsert_product creates a new row, then updates it on second call."""
    # Arrange
    summary = ProductSummary(Id="TEST01-XXXXXXXXXX", name="Test Product", price=9900)

    # Act: first upsert (create)
    upsert_product(db_client, summary)

    # Assert created
    product = db_client.product.find_unique(where={"id": "TEST01-XXXXXXXXXX"})
    assert product is not None
    assert product.name == "Test Product"

    # Act: upsert again with new name (update)
    updated = ProductSummary(Id="TEST01-XXXXXXXXXX", name="Test Product v2", price=8900)
    upsert_product(db_client, updated)

    # Assert updated
    product2 = db_client.product.find_unique(where={"id": "TEST01-XXXXXXXXXX"})
    assert product2 is not None
    assert product2.name == "Test Product v2"


def test_record_snapshot_change_on_write(db_client: Prisma) -> None:
    """record_snapshot_if_changed only writes a new row when price or stock changes."""
    # Need a product first
    summary = ProductSummary(Id="TEST02-XXXXXXXXXX", name="Price Test", price=5000)
    upsert_product(db_client, summary)

    button = ProductButton(
        **{
            "Id": "TEST02-XXXXXXXXXX",
            "ButtonType": "buy",
            "SaleStatus": 1,
            "Price": {"P": 5000, "M": 5000},
            "Qty": 10,
            "isPreOrder24h": False,
        }
    )

    # First record: should write (True)
    wrote = record_snapshot_if_changed(db_client, button)
    assert wrote is True
    count1 = db_client.pricesnapshot.count(where={"productId": "TEST02-XXXXXXXXXX"})
    assert count1 == 1

    # Same price/stock: should NOT write (False)
    wrote2 = record_snapshot_if_changed(db_client, button)
    assert wrote2 is False
    count2 = db_client.pricesnapshot.count(where={"productId": "TEST02-XXXXXXXXXX"})
    assert count2 == 1  # still 1, not 2

    # Different price: should write (True)
    button2 = ProductButton(
        **{
            "Id": "TEST02-XXXXXXXXXX",
            "ButtonType": "buy",
            "SaleStatus": 1,
            "Price": {"P": 4500, "M": 5000},
            "Qty": 10,
            "isPreOrder24h": False,
        }
    )
    wrote3 = record_snapshot_if_changed(db_client, button2)
    assert wrote3 is True
    count3 = db_client.pricesnapshot.count(where={"productId": "TEST02-XXXXXXXXXX"})
    assert count3 == 2


def test_add_to_tracked_and_list(db_client: Prisma) -> None:
    """add_to_tracked persists a TrackedProduct; list_tracked returns its product_id."""
    summary = ProductSummary(Id="TEST03-XXXXXXXXXX", name="Track Test", price=3000)
    upsert_product(db_client, summary)

    add_to_tracked(db_client, "TEST03-XXXXXXXXXX", note="watch this")
    tracked = list_tracked(db_client)
    assert "TEST03-XXXXXXXXXX" in tracked


def test_refresh_tracked_writes_snapshot_and_crawllog(db_client: Prisma) -> None:
    """refresh_tracked() fetches buttons for tracked products and writes snapshots + CrawlLog."""
    from unittest.mock import MagicMock, patch

    from pchome.models import ProductButton
    from pchome.pipeline import refresh_tracked

    # Seed: product + tracked entry
    summary = ProductSummary(Id="TEST04-XXXXXXXXXX", name="Refresh Test", price=7000)
    upsert_product(db_client, summary)
    add_to_tracked(db_client, "TEST04-XXXXXXXXXX")

    # Build a fake ProductButton that get_button would return
    fake_button = ProductButton(
        **{
            "Id": "TEST04-XXXXXXXXXX",
            "ButtonType": "buy",
            "SaleStatus": 1,
            "Price": {"P": 7000, "M": 7500},
            "Qty": 5,
            "isPreOrder24h": False,
        }
    )

    # Patch get_button so no real HTTP request is made
    with patch("pchome.pipeline.get_button", return_value=[fake_button]):
        # refresh_tracked opens its own DB connection using DATABASE_URL env var
        # which was set to TEST_DATABASE_URL by the db_client fixture
        refresh_tracked()

    # Assert snapshot written
    count = db_client.pricesnapshot.count(where={"productId": "TEST04-XXXXXXXXXX"})
    assert count == 1

    # Assert CrawlLog written with finishedAt set
    log = db_client.crawllog.find_first(order={"startedAt": "desc"})
    assert log is not None
    assert log.finishedAt is not None
    assert log.successCount == 1
    assert log.errorCount == 0


def test_upsert_product_stub_creates_placeholder(db_client: Prisma) -> None:
    from pchome.db import upsert_product_stub
    upsert_product_stub(db_client, "STUB01-XXXXXXXXXX")
    product = db_client.product.find_unique(where={"id": "STUB01-XXXXXXXXXX"})
    assert product is not None
    assert product.name == "STUB01-XXXXXXXXXX"
    assert product.categoryId == ""


def test_upsert_product_stub_is_idempotent(db_client: Prisma) -> None:
    from pchome.db import upsert_product_stub
    upsert_product_stub(db_client, "STUB02-XXXXXXXXXX")
    upsert_product_stub(db_client, "STUB02-XXXXXXXXXX")
    assert db_client.product.count(where={"id": "STUB02-XXXXXXXXXX"}) == 1


def test_get_history_returns_snapshots_desc(db_client: Prisma) -> None:
    from pchome.db import get_history, upsert_product
    from pchome.models import ProductSummary
    upsert_product(db_client, ProductSummary(Id="HIST01-XXXXXXXXXX", name="H", price=5000))
    for price in [5000, 4500, 4000]:
        db_client.pricesnapshot.create(data={
            "productId": "HIST01-XXXXXXXXXX",
            "price": price,
            "originPrice": 5000,
            "stockStatus": 1,
            "buttonType": "BUY",
        })
    results = get_history(db_client, "HIST01-XXXXXXXXXX", limit=2)
    assert len(results) == 2
    assert hasattr(results[0], "capturedAt")
    assert hasattr(results[0], "stockStatus")
    assert results[0].capturedAt >= results[1].capturedAt


def test_get_history_empty_for_unknown_product(db_client: Prisma) -> None:
    from pchome.db import get_history
    assert get_history(db_client, "UNKNOWN-XXXXXXXXXX", limit=20) == []
