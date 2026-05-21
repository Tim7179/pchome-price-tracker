import argparse
import contextlib
import io
import json
from pathlib import Path
from typing import Any, Callable
from unittest.mock import patch

import httpx
import pytest
import respx
from prisma import Prisma

from pchome.client import PChomeClient

FIXTURES = Path(__file__).parent / "fixtures"


def _capture(func: Callable[..., int], *args: object, **kwargs: object) -> tuple[int, Any]:
    """Call func capturing stdout; return (exit_code, parsed_json)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = func(*args, **kwargs)
    return rc, json.loads(buf.getvalue())


def test_cmd_search_returns_products_and_upserts_db(db_client: Prisma) -> None:
    """_cmd_search fetches search + button data, upserts DB, returns JSON list."""
    from pchome.cli import _cmd_search

    search_payload = json.loads((FIXTURES / "search_response.json").read_text())
    button_payload = json.loads((FIXTURES / "button_response.json").read_text())

    with respx.mock(assert_all_mocked=True, assert_all_called=False) as mock_router:
        mock_router.route(host="localhost").pass_through()
        mock_router.get("https://ecshweb.pchome.com.tw/search/v3.3/all/results").mock(
            return_value=httpx.Response(200, json=search_payload)
        )
        mock_router.get("https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod").mock(
            return_value=httpx.Response(200, json=button_payload)
        )

        args = argparse.Namespace(keyword="iPhone", page=1)
        with PChomeClient() as http:
            rc, data = _capture(_cmd_search, args, http, db_client)

    assert rc == 0
    assert isinstance(data, list)
    assert len(data) == 2
    assert data[0]["id"] == "DYAJ2X-1900J84C5"
    assert data[0]["name"] == "iPhone 17 (256G)"
    assert data[0]["price"] == 29900
    assert data[0]["button_type"] == ""
    assert "sale_status" in data[0]
    assert "is_pre_order_24h" in data[0]
    # DB: both products upserted
    assert db_client.product.find_unique(where={"id": "DYAJ2X-1900J84C5"}) is not None
    assert db_client.product.find_unique(where={"id": "DYAJ93-1900J84CH"}) is not None


def test_cmd_product_records_snapshots(db_client: Prisma) -> None:
    """_cmd_product fetches button data and writes PriceSnapshot to DB."""
    from pchome.cli import _cmd_product
    from pchome.db import upsert_product
    from pchome.models import ProductSummary

    upsert_product(db_client, ProductSummary(Id="DYAJ2X-1900J84C5", name="iPhone 17", price=29900))

    button_payload = json.loads((FIXTURES / "button_response.json").read_text())
    single_payload = {"DYAJ2X-1900J84C5-000": button_payload["DYAJ2X-1900J84C5-000"]}
    with respx.mock(assert_all_mocked=True, assert_all_called=False) as mock_router:
        mock_router.route(host="localhost").pass_through()
        mock_router.get("https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod").mock(
            return_value=httpx.Response(200, json=single_payload)
        )
        args = argparse.Namespace(ids=["DYAJ2X-1900J84C5"])
        with PChomeClient() as http:
            rc, data = _capture(_cmd_product, args, http, db_client)

    assert rc == 0
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["id"] == "DYAJ2X-1900J84C5"
    assert data[0]["snapshot_written"] is True
    assert data[0]["price"] == 29900
    assert db_client.pricesnapshot.count(where={"productId": "DYAJ2X-1900J84C5"}) == 1


def test_cmd_track_new_product_auto_fetches(db_client: Prisma) -> None:
    """_cmd_track creates stub Product + snapshot when product not in DB."""
    from pchome.cli import _cmd_track

    button_payload = json.loads((FIXTURES / "button_response.json").read_text())
    single_payload = {"DYAJ2X-1900J84C5-000": button_payload["DYAJ2X-1900J84C5-000"]}
    with respx.mock(assert_all_mocked=True, assert_all_called=False) as mock_router:
        mock_router.route(host="localhost").pass_through()
        mock_router.get("https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod").mock(
            return_value=httpx.Response(200, json=single_payload)
        )
        args = argparse.Namespace(product_id="DYAJ2X-1900J84C5", note="test note")
        with PChomeClient() as http:
            rc, data = _capture(_cmd_track, args, http, db_client)

    assert rc == 0
    assert data["product_id"] == "DYAJ2X-1900J84C5"
    assert data["auto_fetched"] is True
    assert data["name"] == "DYAJ2X-1900J84C5"  # placeholder
    assert data["note"] == "test note"
    assert db_client.pricesnapshot.count(where={"productId": "DYAJ2X-1900J84C5"}) >= 1
    assert db_client.trackedproduct.find_unique(where={"productId": "DYAJ2X-1900J84C5"}) is not None


def test_cmd_track_existing_product_still_snapshots(db_client: Prisma) -> None:
    """_cmd_track writes snapshot even when product already exists in DB."""
    from pchome.cli import _cmd_track
    from pchome.db import upsert_product
    from pchome.models import ProductSummary

    upsert_product(db_client, ProductSummary(Id="DYAJ2X-1900J84C5", name="iPhone 17", price=29900))

    button_payload = json.loads((FIXTURES / "button_response.json").read_text())
    single_payload = {"DYAJ2X-1900J84C5-000": button_payload["DYAJ2X-1900J84C5-000"]}
    with respx.mock(assert_all_mocked=True, assert_all_called=False) as mock_router:
        mock_router.route(host="localhost").pass_through()
        mock_router.get("https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod").mock(
            return_value=httpx.Response(200, json=single_payload)
        )
        args = argparse.Namespace(product_id="DYAJ2X-1900J84C5", note="")
        with PChomeClient() as http:
            rc, data = _capture(_cmd_track, args, http, db_client)

    assert rc == 0
    assert data["auto_fetched"] is False
    assert data["name"] == "iPhone 17"
    assert db_client.pricesnapshot.count(where={"productId": "DYAJ2X-1900J84C5"}) >= 1


def test_cmd_track_not_found_returns_error(db_client: Prisma) -> None:
    """_cmd_track returns product_not_found when API returns empty list."""
    from pchome.cli import _cmd_track

    with respx.mock(assert_all_mocked=True, assert_all_called=False) as mock_router:
        mock_router.route(host="localhost").pass_through()
        mock_router.get("https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod").mock(
            return_value=httpx.Response(200, json=[])
        )
        args = argparse.Namespace(product_id="INVALID-XXXXXXXXXX", note="")
        with PChomeClient() as http:
            rc, data = _capture(_cmd_track, args, http, db_client)

    assert rc == 1
    assert data["error"] == "product_not_found"
    assert data["id"] == "INVALID-XXXXXXXXXX"


def test_cmd_history_returns_snapshots(db_client: Prisma) -> None:
    """_cmd_history returns snapshot time series for a known product."""
    from pchome.cli import _cmd_history
    from pchome.db import upsert_product
    from pchome.models import ProductSummary

    upsert_product(db_client, ProductSummary(Id="DYAJ2X-1900J84C5", name="iPhone 17", price=29900))
    db_client.pricesnapshot.create(data={
        "productId": "DYAJ2X-1900J84C5",
        "price": 29900,
        "originPrice": 29900,
        "stockStatus": 1,
        "buttonType": "buy",
    })

    args = argparse.Namespace(product_id="DYAJ2X-1900J84C5", limit=20)
    with PChomeClient() as http:
        rc, data = _capture(_cmd_history, args, http, db_client)

    assert rc == 0
    assert data["product_id"] == "DYAJ2X-1900J84C5"
    assert data["name"] == "iPhone 17"
    assert len(data["snapshots"]) == 1
    snap = data["snapshots"][0]
    assert snap["price"] == 29900
    assert snap["origin_price"] == 29900
    assert snap["stock_status"] == 1
    assert snap["button_type"] == "buy"
    assert "captured_at" in snap


def test_cmd_history_empty_returns_empty_list(db_client: Prisma) -> None:
    """_cmd_history returns empty snapshots list when none recorded."""
    from pchome.cli import _cmd_history
    from pchome.db import upsert_product
    from pchome.models import ProductSummary

    upsert_product(db_client, ProductSummary(Id="DYAJ2X-1900J84C5", name="iPhone 17", price=29900))

    args = argparse.Namespace(product_id="DYAJ2X-1900J84C5", limit=20)
    with PChomeClient() as http:
        rc, data = _capture(_cmd_history, args, http, db_client)

    assert rc == 0
    assert data["snapshots"] == []


def test_cmd_history_product_not_found(db_client: Prisma) -> None:
    """_cmd_history returns product_not_found when product not in DB."""
    from pchome.cli import _cmd_history

    args = argparse.Namespace(product_id="NOTHERE-XXXXXXXXXX", limit=20)
    with PChomeClient() as http:
        rc, data = _capture(_cmd_history, args, http, db_client)

    assert rc == 1
    assert data["error"] == "product_not_found"
    assert data["id"] == "NOTHERE-XXXXXXXXXX"


def test_cmd_product_with_unseen_product_id(db_client: Prisma) -> None:
    """_cmd_product auto-stubs the Product row even when ID was never search'd."""
    from pchome.cli import _cmd_product

    button_payload = {
        "UNSEEN-XXXXXXXXXX-000": {
            "Id": "UNSEEN-XXXXXXXXXX-000",
            "Qty": 3,
            "isPreOrder24h": 0,
            "isArrival24h": 1,
            "Price": {"P": 5000, "M": 5500},
        }
    }

    with respx.mock(assert_all_mocked=True, assert_all_called=False) as mock_router:
        mock_router.route(host="localhost").pass_through()
        mock_router.get("https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod").mock(
            return_value=httpx.Response(200, json=button_payload)
        )

        args = argparse.Namespace(ids=["UNSEEN-XXXXXXXXXX"])
        with PChomeClient() as http:
            rc, data = _capture(_cmd_product, args, http, db_client)

    assert rc == 0
    assert isinstance(data, list)
    assert data[0]["id"] == "UNSEEN-XXXXXXXXXX"
    assert data[0]["price"] == 5000
    # Product row was auto-stubbed so FK constraint is satisfied
    product = db_client.product.find_unique(where={"id": "UNSEEN-XXXXXXXXXX"})
    assert product is not None


def test_cmd_product_propagates_http_error(db_client: Prisma) -> None:
    """_cmd_product propagates httpx.HTTPStatusError so main() can emit http_error JSON."""
    from pchome.cli import _cmd_product

    fake_request = httpx.Request("GET", "https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod")
    fake_response = httpx.Response(500, request=fake_request)

    with patch(
        "pchome.cli.get_button",
        side_effect=httpx.HTTPStatusError("500 Server Error", request=fake_request, response=fake_response),
    ):
        args = argparse.Namespace(ids=["DYAJ7L-A900GO2W2"])
        with PChomeClient() as http:
            with pytest.raises(httpx.HTTPStatusError):
                _cmd_product(args, http, db_client)
