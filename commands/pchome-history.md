---
allowed-tools: Bash(uv run pchome:*)
description: Show price history for a tracked product
argument-hint: <id> [--limit N]
---

Run `uv run pchome history $ARGUMENTS` and display the results.

Show product name, then a time-series table:
- **時間** (`captured_at`, format: YYYY-MM-DD HH:MM)
- **售價** (`price` 元)
- **原價** (`origin_price` 元)
- **庫存**: `BUY`=✓ 可購買 / `SOLDOUT`=✗ 售完 / `PREORDER`=⏳ 預購中

If `snapshots` is `[]`, tell the user:
> 尚無價格快照。請先執行 `/pchome-product $ARGUMENTS` 抓取一筆，或 `/pchome-track $ARGUMENTS` 加入追蹤。

If `{"error": "product_not_found"}`, tell the user:
> 商品 ID 不在資料庫中。請先執行 `/pchome-track $ARGUMENTS`。

If `{"error": "db_unavailable"}`, tell the user:
> 資料庫未啟動，請執行 `docker compose up -d` 後再試。
