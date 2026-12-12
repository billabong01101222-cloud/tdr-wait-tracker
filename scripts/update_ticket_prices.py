#!/usr/bin/env python3
"""
カレンダー表から日付別チケット料金を抽出し、data/ticket_prices.json を更新するスクリプト。
"""

from __future__ import annotations

import calendar
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.request

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

JST = dt.timezone(dt.timedelta(hours=9))
TARGET_URL = "https://7namakeneco7.blog/disney-ticket-calendar/"
OUTPUT_PATH = "data/ticket_prices.json"
MIN_EXPECTED_DATES = 20


def fetch_html(url: str, retries: int = 2, timeout: int = 30) -> str | None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        "Connection": "close",
    }
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                print(f"[INFO] {url} (try {attempt}) -> status={resp.status}")
                if resp.status != 200:
                    return None
                return resp.read().decode("utf-8", errors="ignore")
        except Exception as e:
            print(f"[ERROR] {url} (try {attempt}) -> {e}")
            if attempt < retries:
                time.sleep(2)
    return None


def parse_price(text: str) -> int | None:
    m = re.search(r"[¥￥]\s*([\d,]{4,6})|([\d,]{4,6})\s*円", text)
    if not m:
        return None
    raw = (m.group(1) or m.group(2)).replace(",", "")
    val = int(raw)
    if 6000 <= val <= 20000:
        return val
    return None


def is_valid_date(year: int, month: int, day: int) -> bool:
    if not (1 <= month <= 12):
        return False
    _, max_day = calendar.monthrange(year, month)
    return 1 <= day <= max_day


def extract_prices_from_tables(html: str) -> dict[str, int]:
    results: dict[str, int] = {}

    if BeautifulSoup is None:
        print("[ERROR] BeautifulSoup が利用できません。")
        return results

    soup = BeautifulSoup(html, "html.parser")
    tables = soup.find_all("table")

    for tbl in tables:
        year: int | None = None
        month: int | None = None

        prev_texts: list[str] = []
        for prev in tbl.find_all_previous(["h1", "h2", "h3", "h4", "p", "div"], limit=8):
            t = prev.get_text(" ", strip=True)
            if t:
                prev_texts.append(t)
        joined_prev = " / ".join(reversed(prev_texts))

        ym_matches = re.findall(r"(20\d{2})\s*年\s*(\d{1,2})\s*月", joined_prev)
        if ym_matches:
            year = int(ym_matches[-1][0])
            month = int(ym_matches[-1][1])

        if not year or not month or not (1 <= month <= 12):
            continue

        _, max_day = calendar.monthrange(year, month)

        for tr in tbl.find_all("tr"):
            for cell in tr.find_all(["td", "th"]):
                cell_text = cell.get_text(" ", strip=True)
                if not cell_text:
                    continue

                price = parse_price(cell_text)
                if price is None:
                    continue

                day_matches = re.findall(r"(?<!\d)(\d{1,2})(?!\d)", cell_text)
                for d_str in day_matches:
                    d_num = int(d_str)
                    if 1 <= d_num <= max_day:
                        key = f"{year}-{month:02d}-{d_num:02d}"
                        if key not in results:
                            results[key] = price
                        break

    return dict(sorted(results.items()))


def load_existing_prices(path: str) -> dict[str, int]:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        raw_prices: dict[str, object] | None = None
        if isinstance(data, dict) and isinstance(data.get("prices"), dict):
            raw_prices = data["prices"]
        elif isinstance(data, dict):
            raw_prices = data

        if raw_prices is None:
            return {}

        cleaned: dict[str, int] = {}
        for k, v in raw_prices.items():
            m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", str(k))
            if not m or not isinstance(v, int):
                continue
            y_val, m_val, d_val = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if is_valid_date(y_val, m_val, d_val):
                cleaned[f"{y_val}-{m_val:02d}-{d_val:02d}"] = v
        return cleaned
    except Exception as e:
        print(f"[WARN] 既存 {path} の読み込みに失敗しました: {e}")
    return {}


def main() -> int:
    html = fetch_html(TARGET_URL)
    if not html:
        print("[WARN] HTMLを取得できなかったため、既存データを維持して終了します。")
        return 0

    fetched = extract_prices_from_tables(html)
    print(f"[INFO] 今回抽出した日付数: {len(fetched)}")

    if len(fetched) < MIN_EXPECTED_DATES:
        print(
            f"[WARN] 抽出件数（{len(fetched)}件）が基準（{MIN_EXPECTED_DATES}件）未満のため、"
            "既存データを保護して更新をスキップします。"
        )
        return 0

    existing = load_existing_prices(OUTPUT_PATH)
    merged = {**existing, **fetched}
    sorted_prices = dict(sorted(merged.items()))

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    payload = {
        "updated_at": dt.datetime.now(JST).isoformat(),
        "source": TARGET_URL,
        "count": len(sorted_prices),
        "prices": sorted_prices,
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"[SUCCESS] {OUTPUT_PATH} を更新しました（合計 {len(sorted_prices)} 日分）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
