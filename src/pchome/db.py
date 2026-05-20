"""Database layer: sync CRUD helpers using prisma-client-py."""

from pchome.models import ProductButton, ProductSummary
from prisma import Prisma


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
