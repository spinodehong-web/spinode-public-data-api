# How to Track Competitor Shopify Catalogs, Tech Stacks, and Hiring Signals via API

*Disclosure: I maintain the Spinode APIs and Apify Actors used in this tutorial.*

A price cut tells you something about a competitor. A price cut in the same week that the company adds a marketing tool and opens new sales roles tells you more. In this tutorial, we'll build a Python script that collects those three signals into one report.

We'll use two interfaces:

- [Spinode Public Data on RapidAPI](https://rapidapi.com/spinodehong/api/spinode-public-data) returns individual snapshots through GET requests. Its BASIC plan includes 50 free requests per month.
- [Shopify Store Catalog Monitor](https://apify.com/spinodehong/shopify-store-catalog-monitor), [Website Tech Stack Detector](https://apify.com/spinodehong/website-tech-stack-detector), and [Company Hiring Signals](https://apify.com/spinodehong/company-hiring-signals-ats) on Apify process batches and compare each run with the previous one.

The script uses only the Python standard library (Python 3.9 or later).

## 1. Start with a small RapidAPI snapshot

Subscribe to the free BASIC plan on RapidAPI and store your key in an environment variable:

```bash
export RAPIDAPI_KEY="your-rapidapi-key"
```

This request reads five products from Allbirds:

```bash
curl -sS \
  'https://spinode-public-data.p.rapidapi.com/v1/shopify-catalog?store=allbirds.com&limit=5' \
  -H "x-rapidapi-key: $RAPIDAPI_KEY" \
  -H 'x-rapidapi-host: spinode-public-data.p.rapidapi.com'
```

The response contains `endpoint`, `fetchedAt`, `count`, a `data` array, and `errors`. Each product has fields such as `productId`, `title`, `minPrice`, `maxPrice`, `discountPercent`, `inStock`, and `productUrl`. Prices are in the storefront's currency, so don't compare prices across different storefronts without checking the currency.

`/v1/tech-stack?domain=allbirds.com` returns detected technologies, analytics tools, marketing pixels, and AI-crawler rules for the same domain.

RapidAPI calls are independent snapshots. If you only use RapidAPI, save each response yourself and compare successive files by `productId`. For recurring monitoring, the Apify Actors already store those snapshots.

## 2. Build a combined monitoring script

Create an Apify API token and export it as `APIFY_TOKEN`. Save the following as `competitor_watch.py`.

The script starts asynchronous Apify runs and polls them. This avoids relying on a single long HTTP connection. It also means that if polling fails, you still have the run ID in the output and can retrieve the result without starting and paying for another run.

```python
#!/usr/bin/env python3
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

APIFY = "https://api.apify.com/v2"
RAPID_HOST = "spinode-public-data.p.rapidapi.com"
TERMINAL = {"SUCCEEDED", "FAILED", "TIMED-OUT", "ABORTED"}


def env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Set the {name} environment variable")
    return value


def request(url, headers, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    headers = dict(headers)
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = Request(url, data=data, headers=headers)
    try:
        with urlopen(req, timeout=90) as response:
            return json.load(response)
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc


def apify(path, payload=None):
    return request(
        APIFY + path,
        {"Authorization": "Bearer " + env("APIFY_TOKEN")},
        payload,
    )


def rapid(endpoint, **params):
    result = request(
        f"https://{RAPID_HOST}/v1/{endpoint}?{urlencode(params)}",
        {
            "x-rapidapi-key": env("RAPIDAPI_KEY"),
            "x-rapidapi-host": RAPID_HOST,
        },
    )
    summary = result.get("summary") or {}
    if result.get("errors") or summary.get("partial"):
        print(
            f"Warning: {endpoint} returned partial data: "
            f"{result.get('errors') or summary.get('warnings')}",
            file=sys.stderr,
        )
    return result


def run_actor(name, actor_input):
    # Do not automatically retry this POST: a retry could start a second paid run.
    run = apify(f"/acts/spinodehong~{name}/runs", actor_input)["data"]
    run_id = run["id"]
    print(f"{name}: run {run_id}", file=sys.stderr)
    deadline = time.monotonic() + 420
    while run["status"] not in TERMINAL:
        if time.monotonic() > deadline:
            raise RuntimeError(f"Still waiting for Apify run {run_id}; check it in Apify Console")
        time.sleep(5)
        run = apify(f"/actor-runs/{run_id}")["data"]
    if run["status"] != "SUCCEEDED":
        raise RuntimeError(f"Apify run {run_id} ended with {run['status']}")

    items = []
    dataset = run["defaultDatasetId"]
    while True:
        page = apify(
            f"/datasets/{dataset}/items?"
            + urlencode({"format": "json", "offset": len(items), "limit": 1000})
        )
        if not page:
            break
        items.extend(page)
    return items


def capture(report, key, fn):
    try:
        report[key] = fn()
    except (RuntimeError, HTTPError, URLError, TimeoutError, KeyError, ValueError) as exc:
        report["errors"][key] = str(exc)


def snapshot(store):
    catalog = rapid("shopify-catalog", store=store, limit=10)
    tech = rapid("tech-stack", domain=store, checkAuxiliaryFiles="true")
    return {
        "catalog": catalog["data"],
        "tech": tech["data"],
        "errors": {},
        "warnings": {
            "catalog": catalog.get("errors", []),
            "tech": tech.get("errors", []),
        },
    }


def monitor(store, careers):
    report = {"catalog": [], "tech": [], "jobs": [], "errors": {}}
    capture(report, "catalog", lambda: run_actor(
        "shopify-store-catalog-monitor",
        {
            "stores": [store],
            "maxProductsPerStore": 10,
            "trackChanges": True,
            "onlyChanges": False,
            "snapshotStoreName": "competitor-watch-shopify",
        },
    ))
    capture(report, "tech", lambda: run_actor(
        "website-tech-stack-detector",
        {
            "domains": [store],
            "checkAuxiliaryFiles": True,
            "trackChanges": True,
            "snapshotStoreName": "competitor-watch-tech",
        },
    ))
    if careers:
        capture(report, "jobs", lambda: run_actor(
            "company-hiring-signals-ats",
            {
                "companies": [careers],
                "maxJobsPerCompany": 10,
                "includeDescription": False,
                "trackChanges": True,
                "snapshotStoreName": "competitor-watch-hiring",
            },
        ))
    return report


def summarize(report):
    lines = [f"# Competitor report: {report['store']}", "", f"Collected: {report['collectedAt']}", ""]
    lines += ["## Catalog", ""]
    for p in report.get("catalog", []):
        if "productId" not in p:
            continue
        status = p.get("changeStatus", "snapshot")
        events = p.get("changeEvents") or []
        lines.append(
            f"- {p.get('title')}: minimum price {p.get('minPrice')}, "
            f"in stock: {p.get('inStock')}, status: {status}"
            + (f", events: {json.dumps(events)}" if events else "")
        )
    lines += ["", "## Website technology", ""]
    for t in report.get("tech", []):
        lines.append("- Detected: " + ", ".join(t.get("technologies") or []))
        if t.get("addedTechnologies"):
            lines.append("- Added: " + ", ".join(t["addedTechnologies"]))
        if t.get("removedTechnologies"):
            lines.append("- Removed: " + ", ".join(t["removedTechnologies"]))
    if report.get("jobs"):
        lines += ["", "## Hiring", ""]
        for j in report["jobs"]:
            if "jobId" in j:
                lines.append(
                    f"- {j.get('title')} ({j.get('department') or 'department not listed'}): "
                    f"{j.get('changeType', 'unknown')}"
                )
    if report.get("errors"):
        lines += ["", "## Failed collections", ""]
        for key, error in report["errors"].items():
            lines.append(f"- {key}: {error}")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["snapshot", "monitor"])
    parser.add_argument("--store", default="allbirds.com")
    parser.add_argument("--careers", help="Company domain or supported public ATS board URL")
    args = parser.parse_args()

    if args.mode == "snapshot":
        env("RAPIDAPI_KEY")
        report = snapshot(args.store)
    else:
        env("APIFY_TOKEN")
        report = monitor(args.store, args.careers)

    now = datetime.now(timezone.utc)
    report.update(store=args.store, collectedAt=now.isoformat())
    out = Path("competitor-reports")
    out.mkdir(exist_ok=True)
    stem = args.store.replace("/", "_") + "-" + now.strftime("%Y%m%dT%H%M%S%fZ")
    (out / f"{stem}.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    markdown = summarize(report)
    (out / f"{stem}.md").write_text(markdown)
    print(markdown)
    return 1 if report.get("errors") else 0


if __name__ == "__main__":
    sys.exit(main())
```

A standalone copy of this script is available at [examples/competitor_watch.py](../examples/competitor_watch.py).

## 3. Run the first snapshot, then monitor changes

Start with the two-request snapshot:

```bash
python3 competitor_watch.py snapshot --store allbirds.com
```

Then run the Apify version:

```bash
export APIFY_TOKEN="your-apify-token"
python3 competitor_watch.py monitor --store allbirds.com --careers allbirds.com
```

Hiring data is available only when the company uses one of the nine supported applicant tracking systems: Greenhouse, Lever, Ashby, Workday, Workable, SmartRecruiters, Recruitee, Personio, or Teamtailor. If the domain doesn't reveal a supported board, pass the board URL directly, for example `--careers greenhouse:stripe`. Omit `--careers` to skip hiring collection. A successful Actor run can still contain no jobs if no supported board was found; check the run's `RUN_SUMMARY` record in that case.

Each execution writes a JSON file with the raw data and a Markdown report to `competitor-reports/`. The first Apify run establishes a baseline. Run the same command again the next day, keeping the same snapshot store names, to see changes.

| Signal | Fields to watch |
| --- | --- |
| Product prices and availability | `changeStatus`, `changeEvents`, `priceDelta`, `inStock` |
| Website technology | `addedTechnologies`, `removedTechnologies`, `aiReadinessChanged` |
| Jobs | `changeType`: `baseline`, `new`, `changed`, `unchanged`, or `closed` |

## 4. Avoid false signals

**Keep the collection scope stable.** The example limits the catalog to ten products. A product disappearing from a limited sample doesn't necessarily mean it was discontinued. Increase `maxProductsPerStore` if you need broader coverage, and keep that limit consistent between runs.

**Treat technology detection as evidence, not a complete inventory.** The detector reads public HTTP responses. A tool loaded only after a user interaction, or used only on internal systems, may not appear.

**Don't interpret missing data as a business change.** The script records failed collections separately and exits with a nonzero status if any collection fails. Check those errors before sending alerts. It doesn't automatically retry paid requests; if a request times out, first check whether the original run or request completed.

**Look for combinations over several days.** One discounted product is weak evidence. Several price reductions plus new sales or marketing openings are a better reason to investigate, but public data still doesn't establish why a company made those changes.

## 5. Control costs when scheduling

At the current Apify prices, the example above costs at most about **$0.065 per run in result charges**:

- 10 Shopify products × $0.002 = $0.020
- 1 technology profile × $0.005 = $0.005
- 10 job postings × $0.004 = $0.040

Each Actor start also has a small charge of $0.00005 per GB of memory, with a minimum of one GB. Check the Actor pages for current pricing before increasing limits. Hiring output has no default per-company cap, so always set `maxJobsPerCompany` when testing.

The RapidAPI snapshot uses two requests per store. Running it once a day for one store uses about 60 requests in a 30-day month, which exceeds the free 50-request allowance. Use it for ad hoc checks, or run it weekly.

For a daily report on Linux or macOS, put the environment variables in a private file readable only by your user, and load that file from cron. Run one monitoring job at a time for a given snapshot store so that runs don't overlap. Use separate snapshot store names for independent watchlists.

## Extending the workflow

The same Apify runner works with two other Actors by changing the Actor name and input:

- [Public Government Tenders & Procurement Intelligence](https://apify.com/spinodehong/public-tenders-procurement-intel) collects UK and EU tenders and US federal grants.
- [App Store ASO Intelligence](https://apify.com/spinodehong/app-store-aso-intelligence) tracks App Store keyword rankings and app changes.

For agents that make occasional calls without an account, the 15 RapidAPI endpoints are also listed in the [x402 catalog](https://www.spinode.cc/x402/catalog), where each request is paid in USDC on Base or Solana. The [API documentation repository](https://github.com/spinodehong-web/spinode-public-data-api) contains the OpenAPI specification and additional examples.
