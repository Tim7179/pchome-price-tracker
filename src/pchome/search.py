"""PChome product search via the public search API."""

from pchome.client import PChomeClient
from pchome.models import ProductSummary

_SEARCH_URL = "https://ecshweb.pchome.com.tw/search/v3.3/all/results"


def search(client: PChomeClient, keyword: str, page: int = 1) -> list[ProductSummary]:
    """Search PChome for products matching *keyword*.

    Args:
        client: Configured :class:`PChomeClient` instance.
        keyword: Search term.
        page: Result page number (1-based).

    Returns:
        List of :class:`ProductSummary` for every product on the page.
    """
    response = client.get(
        _SEARCH_URL,
        params={"q": keyword, "page": page, "sort": "sale/dc"},
    )
    response.raise_for_status()
    prods: list[dict[str, object]] = response.json()["prods"]
    return [ProductSummary.model_validate(item) for item in prods]
