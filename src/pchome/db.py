"""Database layer: sync CRUD helpers using prisma-client-py."""

from typing import TYPE_CHECKING

from pchome.models import ProductButton, ProductSummary
from prisma import Prisma

if TYPE_CHECKING:
    from prisma.models import PriceSnapshot


def upsert_product(client: Prisma, summary: ProductSummary) -> None:
    """Upsert product into Product table using PChome ID as key."""
    client.product.upsert(
        where={"id": summary.id},
        data={
            "create": {
                "id": summary.id,
                "name": summary.name,
                "categoryId": summary.category_id,
                "picUrl": "",
            },
            "update": {"name": summary.name, "categoryId": summary.category_id},
        },
    )


def record_snapshot_if_changed(client: Prisma, button: ProductButton) -> bool:
    """Write PriceSnapshot only when price or stockStatus changed; return True if written."""
    latest = client.pricesnapshot.find_first(
        where={"productId": button.id},
        order={"capturedAt": "desc"},
    )
    if (
        latest is not None
        and latest.price == button.price
        and latest.stockStatus == button.sale_status
    ):
        # Touch product to advance lastSeenAt (@updatedAt fires on any update)
        client.product.update(where={"id": button.id}, data={})
        return False
    client.pricesnapshot.create(
        data={
            "productId": button.id,
            "price": button.price,
            "originPrice": button.origin_price,
            "stockStatus": button.sale_status,
            "buttonType": button.button_type,
        }
    )
    return True


def add_to_tracked(client: Prisma, product_id: str, note: str = "") -> None:
    """Add product to TrackedProduct (upsert on productId)."""
    client.trackedproduct.upsert(
        where={"productId": product_id},
        data={
            "create": {"productId": product_id, "note": note},
            "update": {"note": note},
        },
    )


def list_tracked(client: Prisma) -> list[str]:
    """Return product IDs of all enabled TrackedProducts."""
    rows = client.trackedproduct.find_many(where={"enabled": True})
    return [r.productId for r in rows]


def upsert_product_stub(client: Prisma, product_id: str) -> None:
    """Create a minimal Product row using the ID as a placeholder name."""
    client.product.upsert(
        where={"id": product_id},
        data={
            "create": {"id": product_id, "name": product_id, "categoryId": ""},
            "update": {},
        },
    )


def get_history(client: Prisma, product_id: str, limit: int = 20) -> "list[PriceSnapshot]":
    """Return PriceSnapshots for product_id ordered newest-first, up to limit."""
    return client.pricesnapshot.find_many(
        where={"productId": product_id},
        order={"capturedAt": "desc"},
        take=limit,
    )
