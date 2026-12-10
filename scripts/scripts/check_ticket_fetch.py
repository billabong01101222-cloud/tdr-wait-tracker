#!/usr/bin/env python3
"""
公式運営カレンダーから日付と1デーパスポート（大人）料金が取得できるかを確認するテストスクリプト。
"""

from __future__ import annotations

import datetime as dt
import re
import urllib.request

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

JST = dt.timezone(dt.timedelta(hours=9))

CANDIDATE_URLS = [
    "https://www.tokyodisneyresort.jp/tdl/monthly/calendar.html",
    "https://www.tokyodisneyresort.jp/tds/monthly/calendar.html",
]


def fetch_html(url: str) -> str | None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            print(f"[INFO] {url} -> status={resp.status}, content_type={resp.headers.get('Content-Type')}")
            if resp.status != 200:
                return None
            return resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"[ERROR] {url} -> {e}")
        return None


def extract_prices_from_html(html: str, default_year: int) -> dict[str, int]:
    results: dict[str, int] = {}

    if BeautifulSoup is not None:
        text = BeautifulSoup(html, "html.parser").get_text("\n", strip=True)
    else:
        text = re.sub(r"<[^>]+>", "\n", html)

    ym_match = re.search(r"(20\d{2})\s*年\s*(\d{1,2})\s*月", text)
    year = int(ym_match.group(1)) if ym_match else default_year
    month = int(ym_match.group(2)) if ym_match else dt.datetime.now(JST).month

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    current_day: int | None = None

    for ln in lines:
        m_day = re.match(r"^(\d{1,2})\s*\([日月火水木金土]\)$", ln)
        if m_day:
            current_day = int(m_day.group(1))
            continue

        m_inline = re.search(r"\b(\d{1,2})\s*\([日月火水木金土]\).*?[¥￥]\s*([\d,]{4,6})", ln)
        if m_inline:
            d_num = int(m_inline.group(1))
            price_num = int(m_inline.group(2).replace(",", ""))
            if 1 <= d_num <= 31 and 6000 <= price_num <= 20000:
                results[f"{year}-{month:02d}-{d_num:02d}"] = price_num
            continue

        if current_day is not None:
            m_price = re.search(r"[¥￥]\s*([\d,]{4,6})|([\d,]{4,6})\s*円", ln)
            if m_price:
                raw_p = m_price.group(1) or m_price.group(2)
                price_num = int(raw_p.replace(",", ""))
                if 6000 <= price_num <= 20000:
                    results[f"{year}-{month:02d}-{current_day:02d}"] = price_num
                    current_day = None

    return results


def main() -> None:
    now = dt.datetime.now(JST)
    for url in CANDIDATE_URLS:
        html = fetch_html(url)
        if not html:
            continue
        print(f"[INFO] HTML length={len(html)}")
        prices = extract_prices_from_html(html, now.year)
        print(f"[RESULT] extracted count={len(prices)}")
        for k in sorted(prices.keys())[:10]:
            print(f"  {k}: ¥{prices[k]:,}")
        if not prices:
            print("[WARN] 料金を抽出できませんでした。JS動的描画かDOM構造が想定と異なる可能性があります。")
            print("[HINT] 先頭600文字:", repr(html[:600]))


if __name__ == "__main__":
    main()
