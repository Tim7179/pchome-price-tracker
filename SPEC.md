# Feature: PChome 商品資料抓取 + 歷史價格追蹤

## Goals

1. **CLI 直接查**: 在 Claude Code 內透過自然語言或 slash command（`/pchome-search`、`/pchome-product`、`/pchome-track`、`/pchome-history`）即時查 PChome 商品資料。
2. **長期累積快照**: 每一次抓取的價格、庫存、原價、促銷價自動寫入 PostgreSQL；採 change-on-write 策略（價格/庫存未變動不重複寫入）。
3. **為推播 / 預購監控打底**: 資料模型預留 `PriceAlert`、`UpcomingProduct` 表，Phase Next 可直接接 Telegram bot 與預購開賣偵測。

## Requirements

### 功能需求

| 編號 | 需求 |
|------|------|
| F1 | 給定關鍵字回傳 PChome 24h 商品搜尋結果（前 10 筆 + 分頁支援） |
| F2 | 給定一個或多個商品 ID 批次取得即時 button 資料（價格、庫存、ButtonType、SaleStatus） |
| F3 | 給定商品 ID 取得 spec 資料（含 `isPreOrder24h` 預購旗標），正確處理 JSONP wrapper |
| F4 | 將商品加入追蹤清單（`TrackedProduct`），可選備註與啟用旗標 |
| F5 | 列出某商品的歷史價格時間序列（最近 N 筆 / 全部 / 區間） |
| F6 | 每次抓取自動產生 `CrawlLog`，含 batchId、起訖時間、成功/失敗計數 |

### 非功能需求

| 編號 | 需求 |
|------|------|
| N1 | 每次 HTTP 請求間隔至少 1 秒（rate-limit 保護） |
| N2 | 帶一般瀏覽器 User-Agent；不模擬登入；不送 cookie |
| N3 | `PriceSnapshot` 採 change-on-write：與最新一筆比對，price / stockStatus 相同則只更新 `Product.lastSeenAt`，不新增 snapshot |
| N4 | 重啟可恢復：所有任務狀態存 DB，無記憶體狀態 |
| N5 | 連線設定走 `DATABASE_URL` 環境變數；`.env` 不入 git |

## Architecture

### 兩個域

```
┌─────────────────────────────┐
│  HTTP 抓取層 (src/pchome/)   │
│  ─────────────────────────  │
│  client.py   ── httpx + UA  │
│  search.py   ── 搜尋 API     │
│  product.py  ── button/spec  │
│  models.py   ── Pydantic     │
└──────────────┬──────────────┘
               │ (純函式，無 DB 依賴)
               ▼
┌─────────────────────────────┐
│  資料持久化層                 │
│  ─────────────────────────  │
│  prisma/schema.prisma       │
│  src/pchome/db.py           │
│  src/pchome/pipeline.py     │
└─────────────────────────────┘
               │
               ▼
┌─────────────────────────────┐
│  使用者介面層                 │
│  ─────────────────────────  │
│  commands/pchome-*.md       │
│  skills/pchome-scraping/    │
└─────────────────────────────┘
```

### 關鍵檔案

| 路徑 | 角色 |
|------|------|
| `src/pchome/client.py` | `PChomeClient`：httpx wrapper、UA、retry、rate-limit |
| `src/pchome/search.py` | 搜尋 API（`ecshweb.pchome.com.tw/search/v3.3/all/results`） |
| `src/pchome/product.py` | button + spec API（`ecapi.pchome.com.tw/ecshop/prodapi/v2/prod/*`） |
| `src/pchome/models.py` | Pydantic models（ProductSummary、ProductButton、ProductSpec） |
| `src/pchome/db.py` | Prisma client wrapper（upsert / record_snapshot_if_changed） |
| `src/pchome/pipeline.py` | `refresh_tracked()` 主流程 |
| `prisma/schema.prisma` | PostgreSQL schema（6 個 model） |
| `docker-compose.yml` | PG 18 + pgAdmin |
| `commands/pchome-*.md` | 4 個 slash command |
| `skills/pchome-scraping/SKILL.md` | 自動觸發知識（API 端點清單） |
| `.claude/agents/pchome-investigator.md` | API 結構研究專用唯讀 agent |

### 資料流

```
/pchome-search iPhone
  → search.py.search("iPhone")
  → ecshweb.pchome.com.tw/search/v3.3/...
  → ProductSummary[]
  → db.upsert_products()  (寫入/更新 Product 表)
  → 回傳 Claude 整理過的清單

/pchome-track DYAJ7L-A900GO2W2
  → db.add_to_tracked(id)
  → 排程腳本（Phase Next）每小時跑：
     pipeline.refresh_tracked()
       → product.get_button(ids)
       → db.record_snapshot_if_changed()
       → CrawlLog
```

## Constraints

| 編號 | 限制 |
|------|------|
| C1 | **不爬登入頁**：所有抓取限定公開無需 cookie 的 API |
| C2 | **不存使用者個資**：DB 內只存商品資料，無 user-identifiable 資料 |
| C3 | **所有 schema 變更走 prisma migrate**：禁止手動改 DB；變更必須有對應 migration 檔 |
| C4 | **商品 ID 用 PChome 原始 ID（如 `DYAJ7L-A900GO2W2`）**：不重編、不雜湊；可作為跨系統穩定鍵 |
| C5 | **價格欄位用 Int（元）**：避免浮點數誤差；台幣無小數 |
| C6 | **不繞 rate-limit**：每次 HTTP request 間隔最少 1 秒；連續錯誤指數退避 |
| C7 | **Python 主語言**：所有抓取與 pipeline 用 Python 3.11+；不混 Node.js |

## Acceptance Criteria

| 編號 | 驗收條件 | 對應 Phase |
|------|---------|-----------|
| A1 | `.claude/settings.local.json` 存在且 `Read` 在 allow、`curl:*` 在 ask、`rm -rf:*` 在 deny | Phase 0a |
| A2 | `uv sync` 成功 + `docker compose ps` 顯示 `pchome-postgres-1` running | Phase 1 |
| A3 | `uv run pytest tests/test_client.py -v` 三條測試（search / button / spec JSONP）全綠 | Phase 2 |
| A4 | `uv run prisma migrate dev --name init` 後 PG 內出現 6 張表（Product / PriceSnapshot / TrackedProduct / UpcomingProduct / PriceAlert / CrawlLog） | Phase 3 |
| A5 | Claude Code 內輸入 `/pchome-search iPhone` 回傳結果並寫入 `Product` 表；`/pchome-track <id>` + `/pchome-history <id>` 看到至少一筆 snapshot | Phase 4 |

## Out of Scope (Phase Next)

- 排程抓取（cron / systemd timer / schedule skill）
- Telegram / Discord / Email 推播通知
- 預購開賣偵測與通知（輪詢 `isPreOrder24h` 從 true → false）
- claude.ai chat 遠端 MCP server
- TimescaleDB hypertable（資料量達千萬筆級再考慮）
- PChome 商店街（mall.pchome.com.tw）支援
- 商品評價、問答、相關推薦資料抓取

## References

- 計畫檔（給使用者批准用）: `~/.claude/plans/pchome-stateless-music.md`
- API 端點清單: `skills/pchome-scraping/references/api-endpoints.md`（Phase 4 寫）
- 社群實作範例:
  - <https://github.com/ALiangLiang/pchome-api>
  - <https://github.com/jumpingchu/PChome-AutoBuy>
  - <https://clu.gitbook.io/python-web-crawler-note/72-pchome-24h-apipa-chong>
