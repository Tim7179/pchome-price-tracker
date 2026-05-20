---
allowed-tools: Bash(uv run pchome:*)
description: Add a product to the price tracking list
argument-hint: <id> [--note TEXT]
---

Run `uv run pchome track $ARGUMENTS` and display the result.

On success confirm: "✓ 已加入追蹤：{name}（ID: {product_id}）"

If `auto_fetched` is `true`, add:
> 商品名稱暫以 ID 代替（搜尋 API 不含名稱）。建議執行 `/pchome-search <關鍵字>` 補完名稱。

If `note` is non-empty, show: "備註：{note}"

If `{"error": "product_not_found"}`, tell the user:
> 找不到商品 `{id}`，請確認 ID 正確或該商品仍在 PChome 上架。

If `{"error": "db_unavailable"}`, tell the user:
> 資料庫未啟動，請執行 `docker compose up -d` 後再試。
