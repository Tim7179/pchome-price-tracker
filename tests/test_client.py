import json
from pathlib import Path

import httpx
import pytest
import respx

from pchome.client import PChomeClient
from pchome.models import ProductButton, ProductSpec, ProductSummary
from pchome.product import get_button, get_spec
from pchome.search import search

FIXTURES = Path(__file__).parent / "fixtures"


@respx.mock
def test_search_returns_product_summaries():
    """search() returns a list of ProductSummary parsed from the search API."""
    payload = json.loads((FIXTURES / "search_response.json").read_text())
    respx.get("https://ecshweb.pchome.com.tw/search/v3.3/all/results").mock(
        return_value=httpx.Response(200, json=payload)
    )
    client = PChomeClient()
    results = search(client, "iPhone")
    assert len(results) == 2
    assert all(isinstance(r, ProductSummary) for r in results)
    assert results[0].id != ""
    assert results[0].name != ""
    assert results[0].price > 0


@respx.mock
def test_get_button_returns_product_buttons():
    """get_button() batch-queries button data and returns ProductButton list."""
    payload = json.loads((FIXTURES / "button_response.json").read_text())
    respx.get("https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod").mock(
        return_value=httpx.Response(200, json=payload)
    )
    client = PChomeClient()
    ids = [k.removesuffix("-000") for k in payload.keys()]
    results = get_button(client, ids)
    assert len(results) == 2
    assert all(isinstance(r, ProductButton) for r in results)
    assert results[0].id == ids[0]


@respx.mock
def test_get_spec_parses_jsonp_wrapper():
    """get_spec() correctly strips the JSONP wrapper and returns ProductSpec."""
    raw = (FIXTURES / "spec_response_raw.txt").read_text()
    product_id = "DLAN5P-A90063TEY"
    respx.get(
        f"https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod/{product_id}"
    ).mock(return_value=httpx.Response(200, text=raw))
    client = PChomeClient()
    result = get_spec(client, product_id)
    assert isinstance(result, ProductSpec)
    assert result.id == product_id
    assert isinstance(result.is_pre_order_24h, bool)
