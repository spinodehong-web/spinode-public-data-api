# Spinode Public Data API

**15 real-time public intelligence feeds behind one API key** — domain DNS/SSL, website tech stacks, SEC EDGAR filings, clinical trials and FDA recalls, DeFi yields, cloud outages, Shopify catalogs, App Store ASO, government tenders, FX rates, and more. Every endpoint is a plain `GET` that returns normalized JSON, so there is no scraping infrastructure to run.

- **RapidAPI Hub (subscription, free tier available):** https://rapidapi.com/spinodehong/api/spinode-public-data
- **x402 catalog (pay per request in USDC, no account):** https://www.spinode.cc/x402/catalog
- **Health check:** https://www.spinode.cc/x402/health
- **OpenAPI 3.0 spec:** [`openapi.json`](./openapi.json)

## Quickstart

1. Subscribe to a plan on [RapidAPI Hub](https://rapidapi.com/spinodehong/api/spinode-public-data). The BASIC plan is free (50 requests/month).
2. Copy your `X-RapidAPI-Key` from the RapidAPI dashboard.
3. Call any endpoint through the RapidAPI gateway:

```bash
curl --request GET \
  --url 'https://spinode-public-data.p.rapidapi.com/v1/domain-dns-ssl?domain=spinode.cc' \
  --header 'x-rapidapi-key: YOUR_RAPIDAPI_KEY' \
  --header 'x-rapidapi-host: spinode-public-data.p.rapidapi.com'
```

Runnable scripts: [`examples/quickstart.py`](./examples/quickstart.py) and [`examples/quickstart.mjs`](./examples/quickstart.mjs).

## Endpoints

All 15 endpoints use `GET`. Paths are relative to `https://spinode-public-data.p.rapidapi.com` on RapidAPI, or to `https://www.spinode.cc/x402` for direct x402 calls. Parameters marked `*` are required.

| # | Endpoint | What it returns | Example query |
|---|----------|-----------------|---------------|
| 1 | `/v1/hazard-intel` | Natural disasters (NASA EONET), earthquakes (USGS), and weather disruption risk at major logistics hubs (Open-Meteo) | `?maxItems=20&earthquakeFeed=4.5_week&forecastDays=3` |
| 2 | `/v1/tech-stack` | Website technologies, AI/LLM readiness (`llms.txt`, AI bot rules), `security.txt`, sitemaps, marketing signals | `?domain=stripe.com&checkAuxiliaryFiles=true` |
| 3 | `/v1/domain-dns-ssl` | DNS records, mail provider, SPF/DMARC posture, RDAP registration, TLS certificate, certificate transparency | `?domain=spinode.cc` |
| 4 | `/v1/macro-fx` | World Bank macroeconomic indicators and ECB foreign-exchange reference rates with historical changes | `?baseCurrency=USD&quoteCurrencies=EUR,GBP&fxLookbackDays=30` |
| 5 | `/v1/public-tenders` | Open public procurement notices and grants from UK Contracts Finder, EU TED, and US Grants.gov | `?keywords=software&daysBack=30&maxResultsPerSource=10` |
| 6 | `/v1/sec-edgar` | Recent SEC EDGAR filings for a US public company by ticker, form type, and date | `?ticker=AAPL&forms=10-K,10-Q,8-K&limit=5` |
| 7 | `/v1/fda-trials` | ClinicalTrials.gov studies and openFDA drug recall enforcement reports | `?query=diabetes&status=RECRUITING&limit=5` |
| 8 | `/v1/oss-velocity` | npm or PyPI releases, download velocity, and GitHub repository metrics | `?package=react&ecosystem=npm&includeGithub=true` |
| 9 | `/v1/tech-signals` | Mentions and product launches from Hacker News, Show HN, Lobsters, and DEV | `?query=AI&daysBack=30&limit=5` |
| 10 | `/v1/shopify-catalog` | Public Shopify storefront products, variants, prices, discounts, and availability | `?store=allbirds.com&limit=5` |
| 11 | `/v1/app-store-aso` | Apple App Store app profile and search rankings for up to three keywords | `?appId=324684580&keywords=music,streaming&country=us&limit=5` |
| 12 | `/v1/ai-papers` | Latest arXiv papers, Hugging Face daily papers, and trending Hugging Face models | `?sources=arxiv,hf-papers,hf-models&limit=5` |
| 13 | `/v1/defi-yields` | DeFiLlama protocol TVL and yield pool signals | `?chains=Ethereum,Base&sort=tvl&limit=5` |
| 14 | `/v1/cloud-outages` | Current status, degraded components, and incidents for major SaaS and cloud providers | `?providers=github,cloudflare,openai&incidentLimit=3` |
| 15 | `/v1/us-grants` | US Grants.gov funding opportunities and USAspending federal grant and contract awards | `?query=artificial+intelligence&limit=5` |

Required parameters: `sec-edgar` needs `ticker`, `fda-trials` needs `query`, `oss-velocity` needs `package`, `tech-signals` needs `query`, `shopify-catalog` needs `store`, `app-store-aso` needs `appId`, and `us-grants` needs `query`. Full parameter lists, defaults, and enums are in [`openapi.json`](./openapi.json).

## Code examples

### cURL

```bash
export RAPIDAPI_KEY="YOUR_RAPIDAPI_KEY"

# Domain DNS, SSL, and certificate intelligence
curl --request GET \
  --url 'https://spinode-public-data.p.rapidapi.com/v1/domain-dns-ssl?domain=spinode.cc' \
  --header "x-rapidapi-key: $RAPIDAPI_KEY" \
  --header 'x-rapidapi-host: spinode-public-data.p.rapidapi.com'

# Macroeconomic indicators and FX reference rates
curl --request GET \
  --url 'https://spinode-public-data.p.rapidapi.com/v1/macro-fx?baseCurrency=USD&quoteCurrencies=EUR,GBP' \
  --header "x-rapidapi-key: $RAPIDAPI_KEY" \
  --header 'x-rapidapi-host: spinode-public-data.p.rapidapi.com'
```

### Python (`requests`)

```bash
pip install requests
```

```python
import os
import requests

HOST = "spinode-public-data.p.rapidapi.com"
headers = {
    "x-rapidapi-key": os.environ["RAPIDAPI_KEY"],
    "x-rapidapi-host": HOST,
}

dns = requests.get(
    f"https://{HOST}/v1/domain-dns-ssl",
    headers=headers,
    params={"domain": "spinode.cc"},
    timeout=60,
)
dns.raise_for_status()
print(dns.json())

fx = requests.get(
    f"https://{HOST}/v1/macro-fx",
    headers=headers,
    params={"baseCurrency": "USD", "quoteCurrencies": "EUR,GBP"},
    timeout=60,
)
fx.raise_for_status()
print(fx.json())
```

### Node.js (`fetch`, Node 18+)

```js
const HOST = "spinode-public-data.p.rapidapi.com";
const headers = {
  "x-rapidapi-key": process.env.RAPIDAPI_KEY,
  "x-rapidapi-host": HOST,
};

async function get(path, params) {
  const url = new URL(`https://${HOST}${path}`);
  for (const [k, v] of Object.entries(params)) url.searchParams.set(k, v);
  const res = await fetch(url, { headers });
  if (!res.ok) throw new Error(`${path} -> HTTP ${res.status}: ${await res.text()}`);
  return res.json();
}

console.log(await get("/v1/domain-dns-ssl", { domain: "spinode.cc" }));
console.log(await get("/v1/macro-fx", { baseCurrency: "USD", quoteCurrencies: "EUR,GBP" }));
```

## Response behavior

- `200` — JSON result.
- `400` — a required parameter is missing or invalid (checked after authentication).
- `401` / `403` — missing or invalid RapidAPI key or subscription.
- `429` — plan quota exhausted.
- `502` — every upstream source for that endpoint failed.

If only some upstream sources fail, the endpoint still returns the data it could collect, with `summary.partial = true` and details in `summary.warnings`.

## Pricing on RapidAPI

Monthly plans with hard limits:

| Plan | Price | Requests |
|------|-------|----------|
| BASIC | $0 | 50 / month |
| PRO | $10 / month | 1,000 / month |
| ULTRA | $25 / month | 3,000 / month |
| MEGA | $40 / month | 5,000 / month |

Subscribe: https://rapidapi.com/spinodehong/api/spinode-public-data/pricing

## Pay per request with x402

The same 15 endpoints are also available directly at `https://www.spinode.cc/x402` using the [x402](https://www.x402.org/) payment protocol. A direct call without payment returns `HTTP 402` with the payment requirements; an x402 client pays in USDC on Base or Solana and retries. `hazard-intel` and `macro-fx` cost 0.005 USDC per call; the other endpoints cost 0.010 USDC per call. This suits agents and scripts that make occasional calls and do not want a subscription.

Catalog with prices, parameters, and payment details: https://www.spinode.cc/x402/catalog

## Also on Apify Store

The same public-data pipelines are also published as Apify Actors for batch runs, scheduling, and run-over-run change tracking:

| Actor | What it does |
|-------|--------------|
| [Company Hiring Signals: Greenhouse, Lever, Ashby, Workday Jobs](https://apify.com/spinodehong/company-hiring-signals-ats) | Open roles and hiring signals across 9 public ATS platforms, with new, updated, and closed roles tracked between runs |
| [Website Tech Stack, AI-Readiness & Marketing Signals](https://apify.com/spinodehong/website-tech-stack-detector) | 85+ technology detections, `llms.txt` and AI-crawler rules, and tech-stack changes between runs |
| [Public Government Tenders & Procurement Intelligence](https://apify.com/spinodehong/public-tenders-procurement-intel) | UK, EU, and US procurement notices and grants in one schema, with new-tender alerts |
| [Shopify Store Catalog, Pricing & Stock Change Monitor](https://apify.com/spinodehong/shopify-store-catalog-monitor) | Shopify product catalogs with price-drop, restock, and new-product detection between runs |
| [App Store ASO Intelligence: Keyword Ranks, Tracking & Charts](https://apify.com/spinodehong/app-store-aso-intelligence) | App Store keyword rankings, top charts, app metadata, and rank changes for any country |

All Actors by Spinode: https://apify.com/spinodehong

## Competitor monitoring tutorial

[Track competitor Shopify catalogs, tech stacks, and hiring signals via API](./tutorials/competitor-monitoring.md) combines RapidAPI snapshots with scheduled Apify Actor runs to produce JSON and Markdown reports. The standalone Python script is [examples/competitor_watch.py](./examples/competitor_watch.py).

## Data sources

Endpoints aggregate official or public sources, including NASA EONET, USGS, Open-Meteo, the World Bank, the ECB, SEC EDGAR, ClinicalTrials.gov, openFDA, npm, PyPI, GitHub, Hacker News, Lobsters, DEV, arXiv, Hugging Face, DeFiLlama, public status pages, UK Contracts Finder, EU TED, Grants.gov, USAspending, public DNS/RDAP/certificate transparency records, public Shopify storefronts, and Apple's public App Store APIs. Data belongs to its original publishers and is subject to their terms.

## Links

- RapidAPI Hub: https://rapidapi.com/spinodehong/api/spinode-public-data
- x402 catalog: https://www.spinode.cc/x402/catalog
- OpenAPI (live): https://www.spinode.cc/x402/openapi-rapidapi-3.0.json
- Apify Store profile: https://apify.com/spinodehong
