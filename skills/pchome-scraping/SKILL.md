---
name: pchome-scraping
description: Use when user mentions PChome products, searching PChome, price comparison, price tracking, or asks about PChome product IDs, stock status, or price history on PChome 24h shopping.
---

# PChome Scraping

## Overview

This plugin wraps the PChome 24h public JSON APIs to search products, fetch real-time prices, and track price history in PostgreSQL. No login required.

## Slash Commands

| Command | Usage | What it does |
|---------|-------|--------------|
| `/pchome-search <keyword>` | `/pchome-search iPhone` | Search products, upsert to Product table |
| `/pchome-product <id...>` | `/pchome-product DYAJ7L-A900GO2W2` | Fetch button data + write PriceSnapshot |
| `/pchome-track <id>` | `/pchome-track DYAJ7L-A900GO2W2` | Add product to TrackedProduct |
| `/pchome-history <id>` | `/pchome-history DYAJ7L-A900GO2W2` | Show price history snapshots |

## Product ID Format

IDs follow `CCCCCC-SSSSSSSSSSS` pattern — 6-char category prefix, hyphen, 11-char SKU.

Examples: `DYAJ7L-A900GO2W2`, `DYAJ2X-1900J84C5`

The 6-char prefix is the `cateId` returned by the search API.

## ButtonType Values

| Value | Meaning |
|-------|---------|
| `buy` | 可購買 ✓ |
| `SOLDOUT` | 售完 ✗ |
| `PREORDER` | 預購中 ⏳ |

## Quick Start

```bash
docker compose up -d          # start PostgreSQL
uv run pchome search iPhone   # search + upsert
uv run pchome product DYAJ7L-A900GO2W2  # fetch + snapshot
```

## API Reference

See `references/api-endpoints.md` for full endpoint table with params and response shapes.
