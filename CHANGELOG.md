# Changelog

All notable changes to this project will be documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.1.0] - 2026-05-20

### Added
- PChome 24h 商品搜尋（`/pchome-search`）
- 即時價格 / 庫存查詢（`/pchome-product`）
- 商品追蹤清單（`/pchome-track`）
- 歷史價格時間序列（`/pchome-history`）
- PostgreSQL 18 schema（6 張表：Product / PriceSnapshot / TrackedProduct / UpcomingProduct / PriceAlert / CrawlLog）
- Change-on-write 快照策略（價格 / 庫存未變動不重複寫入）
- Claude Code plugin manifest + pchome-scraping skill
