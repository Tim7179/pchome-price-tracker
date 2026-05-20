"""PChome product detail fetchers (button status + spec)."""

import json
import re

from pchome.client import PChomeClient
from pchome.models import ProductButton, ProductSpec

_BUTTON_URL = "https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod/button"
_SPEC_URL = "https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod/{product_id}"
_BUTTON_FIELDS = "Id,ButtonType,SaleStatus,Price,Qty,isPreOrder24h"
_SPEC_FIELDS = "Id,Name,isPreOrder24h"


def get_button(client: PChomeClient, ids: list[str]) -> list[ProductButton]:
    """Batch-fetch button/availability info for the given product IDs."""
    response = client.get(
        _BUTTON_URL,
        params={"id": ",".join(ids), "fields": _BUTTON_FIELDS},
    )
    response.raise_for_status()
    items: list[dict[str, object]] = response.json()
    return [ProductButton.model_validate(item) for item in items]


def get_spec(client: PChomeClient, product_id: str) -> ProductSpec:
    """Fetch spec for *product_id*, stripping the JSONP wrapper."""
    url = _SPEC_URL.format(product_id=product_id)
    response = client.get(
        url,
        params={"fields": _SPEC_FIELDS, "callback": "jsonpcb_spec"},
    )
    response.raise_for_status()
    text = response.text
    match = re.search(r"jsonpcb_spec\((.+?)\)\s*\}\s*catch", text, re.DOTALL)
    if match is None:
        raise ValueError(f"Unexpected JSONP response for product {product_id!r}: {text[:200]}")
    data: dict[str, object] = json.loads(match.group(1))
    return ProductSpec.model_validate(data)
