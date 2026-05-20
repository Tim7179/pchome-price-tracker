# TODO

> 本檔追蹤 MVP 剩餘工作。完成後刪除或歸檔。
> 最後更新：2026-05-20（Phase 2 + 3 完成）

---

## Phase 4 — Plugin 包裝（未開始）

### 4a. Commands

| 檔案 | 功能 |
|------|------|
| `commands/pchome-search.md` | `/pchome-search <keyword>` — 呼叫 `search.py`，回傳前 10 筆並 upsert `Product` 表 |
| `commands/pchome-product.md` | `/pchome-product <id...>` — 批次查 button + spec，寫 `PriceSnapshot` |
| `commands/pchome-track.md` | `/pchome-track <id>` — 加入 `TrackedProduct` |
| `commands/pchome-history.md` | `/pchome-history <id>` — 列出該商品 snapshot 時間序列 |

### 4b. Skill

- `skills/pchome-scraping/SKILL.md` — 自動觸發描述（使用者提到 PChome 商品 / 比價 / 價格追蹤時載入）；內含 API 端點與 ID 格式說明
- `skills/pchome-scraping/references/api-endpoints.md` — 完整 API 端點表格（search / button / spec URL、params、response shape）

### 4c. Plugin manifest

- 補完 `.claude-plugin/plugin.json` metadata（commands 清單、skill 路徑）

### 4d. 驗收（SPEC.md A5）

```
/pchome-search iPhone          → 回傳 10 筆 + 寫入 Product 表
/pchome-track DYAJ7L-A900GO2W2
/pchome-history DYAJ7L-A900GO2W2  → 至少 1 筆 PriceSnapshot
```

---

## 已知技術債（低優先）

| 項目 | 說明 |
|------|------|
| Spec API URL 待驗證 | `product.py` 目前用 `.../prod/{id}?callback=jsonpcb_spec`；文件顯示正確形式為 `.../prod/spec?id={id}&_callback=jsonpcb_spec`。因 ecapi.pchome.com.tw 在台灣境外回傳空 body，無法從本機確認。待從台灣 IP 測試後修正（需同步更新 `tests/test_client.py`）。 |
| `src/pchome/__main__.py` stub | `main()` 僅印提示訊息，尚未接 CLI 入口（Phase 4 補） |
| rate-limit 非 thread-safe | `PChomeClient._last_request` 無 lock；目前單執行緒無影響，多執行緒時再處理 |

---

## 權限設定（需手動執行一次）

```bash
# 允許 curl 自動打 pchome.com.tw（auto mode 擋不了的設定）
sed -i 's|"Bash(prisma generate)",|"Bash(prisma generate)",\n      "Bash(curl *pchome.com.tw*)",|' \
  /home/tim/GitHub/PChome/.claude/settings.local.json
```

---

## Phase Next（MVP 外，備忘）

- 排程抓取：`schedule` skill 或 systemd timer，每小時跑 `refresh_tracked()`
- Telegram 推播：安裝 `telegram` plugin，接 `PriceAlert` 觸發
- 預購監控：輪詢 `isPreOrder24h` true → false
- TimescaleDB：`PriceSnapshot` 超千萬筆時啟用 hypertable
