"""CLI subcommands for pchome-scraper. Each outputs JSON to stdout."""

import argparse
import json
import sys
from collections.abc import Callable
from datetime import UTC

import httpx
from dotenv import load_dotenv

from pchome.client import PChomeClient
from pchome.db import (
    add_to_tracked,
    get_history,
    record_snapshot_if_changed,
    upsert_product,
    upsert_product_stub,
)
from pchome.product import get_button
from pchome.search import search as _search
from prisma import Prisma

_CmdFn = Callable[[argparse.Namespace, PChomeClient, Prisma], int]


def _cmd_search(args: argparse.Namespace, http: PChomeClient, db: Prisma) -> int:
    summaries = _search(http, args.keyword, args.page)
    ids = [s.id for s in summaries]
    buttons = get_button(http, ids)
    button_map = {b.id: b for b in buttons}
    for s in summaries:
        upsert_product(db, s)
    results = []
    for s in summaries:
        btn = button_map.get(s.id)
        results.append({
            "id": s.id,
            "name": s.name,
            "price": s.price,
            "category_id": s.category_id,
            "sale_status": btn.sale_status if btn else None,
            "button_type": btn.button_type if btn else None,
            "is_pre_order_24h": btn.is_pre_order_24h if btn else None,
        })
    print(json.dumps(results, ensure_ascii=False))
    return 0


def _cmd_product(args: argparse.Namespace, http: PChomeClient, db: Prisma) -> int:
    buttons = get_button(http, args.ids)
    results = []
    for btn in buttons:
        upsert_product_stub(db, btn.id)  # ensure Product row exists for FK
        written = record_snapshot_if_changed(db, btn)
        results.append({
            "id": btn.id,
            "price": btn.price,
            "origin_price": btn.origin_price,
            "sale_status": btn.sale_status,
            "button_type": btn.button_type,
            "qty": btn.qty,
            "is_pre_order_24h": btn.is_pre_order_24h,
            "snapshot_written": written,
        })
    print(json.dumps(results, ensure_ascii=False))
    return 0


def _cmd_track(args: argparse.Namespace, http: PChomeClient, db: Prisma) -> int:
    buttons = get_button(http, [args.product_id])
    if not buttons:
        print(json.dumps({"error": "product_not_found", "id": args.product_id}, ensure_ascii=False))
        return 1
    button = buttons[0]
    product = db.product.find_unique(where={"id": args.product_id})
    auto_fetched = False
    if product is None:
        upsert_product_stub(db, args.product_id)
        auto_fetched = True
    record_snapshot_if_changed(db, button)
    add_to_tracked(db, args.product_id, args.note)
    product = db.product.find_unique(where={"id": args.product_id})
    print(json.dumps({
        "product_id": args.product_id,
        "name": product.name if product else args.product_id,
        "auto_fetched": auto_fetched,
        "note": args.note,
    }, ensure_ascii=False))
    return 0


def _cmd_history(args: argparse.Namespace, _http: PChomeClient, db: Prisma) -> int:
    product = db.product.find_unique(where={"id": args.product_id})
    if product is None:
        print(json.dumps({"error": "product_not_found", "id": args.product_id}, ensure_ascii=False))
        return 1
    snapshots = get_history(db, args.product_id, args.limit)
    print(json.dumps({
        "product_id": args.product_id,
        "name": product.name,
        "snapshots": [
            {
                "price": s.price,
                "origin_price": s.originPrice,
                "stock_status": s.stockStatus,
                "button_type": s.buttonType,
                "captured_at": s.capturedAt.astimezone(UTC).isoformat(),
            }
            for s in snapshots
        ],
    }, ensure_ascii=False))
    return 0


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(prog="pchome", description="PChome 24h scraper CLI")
    sub = parser.add_subparsers(dest="command")

    p_search = sub.add_parser("search", help="Search PChome products")
    p_search.add_argument("keyword", help="Search keyword")
    p_search.add_argument("--page", type=int, default=1)
    p_search.set_defaults(func=_cmd_search)

    p_product = sub.add_parser("product", help="Fetch button data for product IDs")
    p_product.add_argument("ids", nargs="+", help="One or more product IDs")
    p_product.set_defaults(func=_cmd_product)

    p_track = sub.add_parser("track", help="Add product to tracking list")
    p_track.add_argument("product_id", help="Product ID")
    p_track.add_argument("--note", default="", help="Optional note")
    p_track.set_defaults(func=_cmd_track)

    p_history = sub.add_parser("history", help="Show price history")
    p_history.add_argument("product_id", help="Product ID")
    p_history.add_argument("--limit", type=int, default=20)
    p_history.set_defaults(func=_cmd_history)

    args = parser.parse_args()
    if args.command is None:
        parser.print_help(sys.stderr)
        return 1

    db = Prisma()
    try:
        db.connect()
    except Exception as e:
        print(json.dumps({"error": "db_unavailable"}, ensure_ascii=False))
        print(str(e), file=sys.stderr)
        return 1

    try:
        func: _CmdFn = args.func
        with PChomeClient() as http:
            return func(args, http, db)
    except httpx.HTTPStatusError as e:
        payload = {"error": "http_error", "status": e.response.status_code}
        print(json.dumps(payload, ensure_ascii=False))
        print(str(e), file=sys.stderr)
        return 1
    except Exception as e:
        print(json.dumps({"error": "unexpected", "message": str(e)}, ensure_ascii=False))
        print(str(e), file=sys.stderr)
        return 1
    finally:
        db.disconnect()
