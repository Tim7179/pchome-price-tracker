---
allowed-tools: Bash(uv run pchome:*)
description: Search PChome 24h products and show results with stock status
argument-hint: <keyword> [--page N]
---

Run `uv run pchome search $ARGUMENTS` and display the results.

The output is a JSON array. Display a table with columns:
- **ID** (`id`)
- **商品名稱** (`name`)
- **售價** (`price` 元)
- **庫存** — translate `button_type`: `BUY`=✓ 可購買 / `SOLDOUT`=✗ 售完 / `PREORDER`=⏳ 預購中 / `null`=未知

After the table add: "共 N 筆，其中 M 筆可購買（`button_type` == `BUY`）"

If the result is `{"error": "db_unavailable"}` or the command exits non-zero with a connection error, tell the user:
> 資料庫未啟動，請執行 `docker compose up -d` 後再試。
