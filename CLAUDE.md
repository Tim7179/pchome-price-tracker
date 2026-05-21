# Current focus

MVP（Phase 1–4）已完成。目前在 **Phase Next 準備階段**：
- 技術債：Spec API URL 待台灣 IP 驗證（見 `TODO.md`）
- 下一個功能：排程抓取（`schedule` skill）或 Telegram 推播

詳細待辦見 `TODO.md`。

# Bash commands

- `docker compose up -d` — 啟動 PostgreSQL 18（必須先有 `.env`）
- `docker compose ps` — 確認 DB 是否 healthy
- `uv sync --all-extras` — 安裝/同步依賴（含 dev 工具）
- `uv run pytest -v` — 跑所有測試
- `uv run pytest tests/test_client.py::test_search -v` — 跑單一測試（偏好這個）
- `uv run ruff check src/` — lint
- `uv run mypy` — 型別檢查
- `uv run prisma migrate dev --name <name>` — 建立 + 套用 migration
- `uv run prisma generate` — 重新產生 Python client
- `uv run prisma studio` — 開 DB GUI

# Python 執行規則

- **所有 Python 相關任務一律使用 `uv`**：`uv run`、`uv sync`、`uv add`、`uv pip` 等
- 禁止直接呼叫 `python`、`pip`、`pytest`、`mypy`、`ruff`（不帶 `uv run` 前綴）

# Code style

- Python 3.11+，型別註記嚴格（`mypy strict`）
- 用 `httpx`（同步），不要混 `requests`
- 用 `pydantic v2` 做 model；DB ORM 用 `prisma-client-py`
- import 順序由 `ruff` 自動排序
- 行寬 100

# Workflow

- **修改原則**：跟著 `SPEC.md` 走；偏離規格前先更新 SPEC
- **TDD red-commit-green**：先寫測試 → `git commit -m "test: ..."` 凍結 → 寫實作 → 不准改測試
- **修改後**：跑 `uv run pytest`（單一測試優先）+ `uv run ruff check src/`
- **DB schema 變動**：永遠走 `prisma migrate dev`；不要手動改 DB
- **調查多個獨立模組時**：使用平行 subagent；依情境選擇合適 model（Haiku 做機械性任務、Sonnet 做整合/審查、Opus 做架構設計）

# Repo etiquette

- 分支命名：`feature/xxx`、`fix/xxx`、`test/xxx`
- Commit prefix：`feat:` / `fix:` / `test:` / `chore:` / `docs:` / `refactor:`
- TDD 流程中，測試與實作分開 commit（測試先 commit 後實作再 commit）
- 不要 force push 到 main

# Project context

這是一個 PChome 24h 購物站的資料抓取與歷史價格追蹤工具。MVP 範圍見 `SPEC.md`。

**重要決策**：
- DB 用 PostgreSQL 18（Docker Compose）；schema 在 `prisma/schema.prisma`
- 抓取走 PChome 公開 JSON API（`ecshweb.pchome.com.tw/search/v3.3` + `ecapi.pchome.com.tw/ecshop/prodapi/v2`），不需登入
- 每次請求間隔 1 秒，帶一般瀏覽器 UA
- 價格存 Int（元），不用浮點數
- `PriceSnapshot` 採 change-on-write：價格/庫存不變不重複寫

# Reusable subagents

- `pchome-investigator`（`.claude/agents/`）— PChome API 結構研究專用唯讀 agent。API 改版或新增端點時呼叫它，不要自己重摸索。

# References

- `SPEC.md` — SDD 規格（單一真實來源）
- `~/.claude/plans/pchome-stateless-music.md` — 初始批准的計畫
- `skills/pchome-scraping/references/api-endpoints.md` — PChome API 端點清單（Phase 4 建立）
