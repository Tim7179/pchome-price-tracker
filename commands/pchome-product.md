---
allowed-tools: Bash(uv run pchome:*)
description: Fetch current button data for product IDs and record price snapshots
argument-hint: <id> [<id2> ...]
---

Run `uv run pchome product $ARGUMENTS` and display the results.

The output is a JSON array. For each item display:
- **ID** | **售價** (`price` 元) | **原價** (`origin_price` 元)
- **庫存**: `BUY`=✓ 可購買 / `SOLDOUT`=✗ 售完 / `PREORDER`=⏳ 預購中
- **快照**: `snapshot_written: true` → "✓ 寫入新快照" / `false` → "— 價格未變，未寫入新快照"

If `{"error": "db_unavailable"}`, tell the user:
> 資料庫未啟動，請執行 `docker compose up -d` 後再試。
