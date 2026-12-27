#!/usr/bin/env python3
"""Spinode Public Data API quickstart (RapidAPI).

Usage:
    pip install requests
    export RAPIDAPI_KEY="YOUR_RAPIDAPI_KEY"
    python examples/quickstart.py
"""
import json
import os
import sys

import requests

HOST = "spinode-public-data.p.rapidapi.com"

CALLS = [
    ("/v1/domain-dns-ssl", {"domain": "spinode.cc"}),
    ("/v1/macro-fx", {"baseCurrency": "USD", "quoteCurrencies": "EUR,GBP"}),
]


def main() -> int:
    api_key = os.environ.get("RAPIDAPI_KEY")
    if not api_key:
        print("Set RAPIDAPI_KEY first. Get a free key at "
              "https://rapidapi.com/spinodehong/api/spinode-public-data", file=sys.stderr)
        return 1

    headers = {"x-rapidapi-key": api_key, "x-rapidapi-host": HOST}
    for path, params in CALLS:
        resp = requests.get(f"https://{HOST}{path}", headers=headers, params=params, timeout=60)
        print(f"\n=== GET {path} {params} -> HTTP {resp.status_code} ===")
        try:
            print(json.dumps(resp.json(), indent=2, ensure_ascii=False)[:4000])
        except ValueError:
            print(resp.text[:2000])
        if resp.status_code != 200:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
