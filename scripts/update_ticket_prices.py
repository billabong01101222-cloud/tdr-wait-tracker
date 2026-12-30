#!/usr/bin/env python3
"""Validate manually maintained ticket prices.

Prices must be checked on the official ticket page and entered by a person.
This script deliberately does not scrape third-party blogs or the official site.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

PATH = Path("data/ticket_prices.json")
OFFICIAL_URL = "https://www.tokyodisneyresort.jp/ticket/index.html"


def main() -> int:
    data = json.loads(PATH.read_text(encoding="utf-8"))
    prices = data.get("prices")
    if not isinstance(prices, dict):
        print("[ERROR] prices must be an object")
        return 1
    for date_text, price in prices.items():
        try:
            dt.date.fromisoformat(date_text)
        except ValueError:
            print(f"[ERROR] invalid date: {date_text}")
            return 1
        if not isinstance(price, int) or not 1000 <= price <= 30000:
            print(f"[ERROR] invalid price: {date_text}={price!r}")
            return 1
    if data.get("source") != OFFICIAL_URL:
        print("[ERROR] source must be the official ticket page")
        return 1
    print(f"[OK] {len(prices)} manually checked prices")
    return 0


if __name__ == "__main__":
    sys.exit(main())
