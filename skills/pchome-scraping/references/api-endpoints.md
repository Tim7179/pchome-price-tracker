# PChome API Endpoints

## Search API

**URL:** `https://ecshweb.pchome.com.tw/search/v3.3/all/results`  
**Method:** GET  
**Auth:** none (public)

### Parameters

| Param | Type | Example | Notes |
|-------|------|---------|-------|
| `q` | string | `iPhone` | keyword |
| `page` | int | `1` | 1-based |
| `sort` | string | `sale/dc` | sort by sales desc |

### Response Shape

```json
{
  "totalRows": 200,
  "totalPage": 10,
  "prods": [
    {
      "Id": "DYAJ2X-1900J84C5",
      "cateId": "DYAJ2X",
      "name": "iPhone 17 (256G)",
      "price": 29900,
      "originPrice": 29900,
      "picS": "/items/DYAJ2X1900J84C5/000001_....jpg",
      "isPChome": 1,
      "BU": "ec"
    }
  ]
}
```

Fields used by this plugin: `Id`, `cateId`, `name`, `price`.

---

## Prod (Price/Availability) API

**URL:** `https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod`  
**Method:** GET  
**Auth:** none (public)

> **Note:** `/prod/button` was decommissioned (returns HTTP 200 empty body). Use `/prod` instead.

### Parameters

| Param | Type | Example | Notes |
|-------|------|---------|-------|
| `id` | string | `DYAJ2X-1900J84C5,DYAJ93-1900J84CH` | comma-separated, up to ~20 IDs |

### Response Shape

```json
{
  "DYAJ2X-1900J84C5-000": {
    "Id": "DYAJ2X-1900J84C5-000",
    "Qty": 100,
    "isPreOrder24h": 0,
    "isArrival24h": 1,
    "Price": {
      "P": 29900,
      "M": 29900
    }
  }
}
```

Response is a dict keyed by `{id}-000` (variant suffix). Strip `-000` to get the canonical product ID.  
`Price.P` = sale price (元 int), `Price.M` = original price.  
`isArrival24h` 1 = ships within 24h (available), 0 = unavailable.  
`ButtonType` / `SaleStatus` are absent; `sale_status` is derived from `isArrival24h`.

---

## Spec API

**URL:** `https://ecapi.pchome.com.tw/ecshop/prodapi/v2/prod/{product_id}`  
**Method:** GET  
**Auth:** none (public)

### Parameters

| Param | Type | Example | Notes |
|-------|------|---------|-------|
| `fields` | string | `Id,Name,isPreOrder24h` | cherry-pick fields |
| `callback` | string | `jsonpcb_spec` | JSONP callback name |

### Response Shape (JSONP-wrapped)

```
try{jsonpcb_spec({"Id":"DYAJ2X-1900J84C5","Name":"iPhone 17 (256G)","isPreOrder24h":false})}catch(e){}
```

Strip wrapper with regex: `jsonpcb_spec\((.+?)\)\s*\}\s*catch` then `json.loads()` the capture group.

**Note:** `ecapi.pchome.com.tw` returns empty body from non-Taiwan IPs. Test the spec endpoint from a Taiwan IP.

---

## Rate Limiting

Requests are throttled to 1 per second by `PChomeClient` (see `src/pchome/client.py`). Not thread-safe.
