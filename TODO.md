# TODO

> 最後更新：2026-05-22（Phase 4 完成，進入 Phase Next 準備）

---

## 已知技術債（低優先）

| 項目 | 說明 |
|------|------|
| Spec API URL 待驗證 | `product.py` 目前用 `.../prod/{id}?callback=jsonpcb_spec`；正確形式可能為 `.../prod/spec?id={id}&_callback=jsonpcb_spec`。ecapi 在台灣境外回傳空 body，須從台灣 IP 確認後修正（同步更新 `tests/test_client.py`）。 |
| rate-limit 非 thread-safe | `PChomeClient._last_request` 無 lock；目前單執行緒無影響，多執行緒時再處理。 |

---

## Phase Next（MVP 外，備忘）

- 排程抓取：`schedule` skill 或 systemd timer，每小時跑 `refresh_tracked()`
- Telegram 推播：安裝 `telegram` plugin，接 `PriceAlert` 觸發
- 預購監控：輪詢 `isPreOrder24h` true → false
- TimescaleDB：`PriceSnapshot` 超千萬筆時啟用 hypertable
