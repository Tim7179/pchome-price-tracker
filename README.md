# pchome-price-tracker

![CI](https://github.com/Tim7179/pchome-price-tracker/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-Apache%202.0-blue)

PChome 24h 購物資料抓取與歷史價格追蹤工具。在 Claude Code 內透過 slash command 即時查詢、自動寫入 PostgreSQL。

## Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) — Python 套件管理
- [Docker](https://docs.docker.com/get-started/get-docker/) + Docker Compose — 執行 PostgreSQL 18

## Quick start

```bash
# 1. 啟動 PostgreSQL 18
cp .env.example .env
docker compose up -d

# 2. 安裝 Python 依賴
uv sync --all-extras

# 3. 初始化資料庫 schema
uv run prisma migrate dev --name init
uv run prisma generate

# 4. 跑測試
uv run pytest -v

# 5. 在 Claude Code 內使用
# /pchome-search iPhone 15
# /pchome-track DYAJ7L-A900GO2W2
# /pchome-history DYAJ7L-A900GO2W2
```

## Project layout

```
.
├── .claude/
│   ├── settings.local.json     # 保守權限（讀+寫專案內自動，其他跳通知）
│   └── agents/
│       └── pchome-investigator.md  # API 結構研究專用唯讀 agent
├── .claude-plugin/plugin.json  # plugin 識別
├── SPEC.md                     # SDD 規格（單一真實來源）
├── CLAUDE.md                   # 給 Claude 看的專案上下文
├── docker-compose.yml          # PG 18 + pgAdmin
├── pyproject.toml              # uv 管理
├── prisma/schema.prisma        # DB schema
├── src/pchome/                 # Python 主程式
│   ├── client.py
│   ├── search.py
│   ├── product.py
│   ├── models.py
│   ├── db.py
│   └── pipeline.py
├── tests/                      # pytest + respx
├── commands/                   # 4 個 slash command
└── skills/pchome-scraping/     # 自動觸發的 skill
```

## 開發守則

- **TDD red-commit-green**：先寫測試 → `git commit -m "test: ..."` → 寫實作 → 測試全綠（過程中不改測試）
- **schema 變更走 prisma migrate**：禁止手動改 DB
- **rate-limit**：所有 HTTP 請求間隔最少 1 秒
- **不存使用者個資**：只存商品資料

詳細規格見 `SPEC.md`，開發指引見 `CLAUDE.md`。

## License

Apache 2.0 — see [LICENSE](LICENSE).
