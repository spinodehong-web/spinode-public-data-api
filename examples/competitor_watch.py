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
