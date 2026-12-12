#!/usr/bin/env python3
"""
指定した複数URLから応答ステータス・料金表記・日付別料金が取得できるかを確認するテストスクリプト。
"""

from __future__ import annotations

import datetime as dt
import re
import time
import urllib.request

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

JST = dt.timezone(dt.timedelta(hours=9))

CANDIDATE_URLS = [
    "https://www.tokyodisneyresort.jp/ticket/index.html",
    "https://7namakeneco7.blog/disney-ticket-calendar/",
]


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
                print(
                    f"[INFO] {url} (try {attempt}) -> status={resp.status}, "
                    f"content_type={resp.headers.get('Content-Type')}"
                )
                if resp.status != 200:
                    return None
                return resp.read().decode("utf-8", errors="ignore")
        except Exception as e:
            print(f"[ERROR] {url} (try {attempt}) -> {e}")
            if attempt < retries:
                time.sleep(2)
    return None


def extract_prices_and_hints(html: str, default_year: int) -> tuple[dict[str, int], list[str]]:
    results: dict[str, int] = {}
    price_lines: list[str] = []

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
        if re.search(r"[¥￥]\s*[\d,]{4,6}|[\d,]{4,6}\s*円", ln):
            if len(price_lines) < 15:
                price_lines.append(ln[:100])

        m_date_price = re.search(
            r"(?:(20\d{2})[-/年])?(\d{1,2})[/月](\d{1,2})日?.*?(?:[¥￥]\s*([\d,]{4,6})|([\d,]{4,6})\s*円)",
            ln,
        )
        if m_date_price:
            y_val = int(m_date_price.group(1)) if m_date_price.group(1) else year
            m_val = int(m_date_price.group(2))
            d_val = int(m_date_price.group(3))
            raw_p = m_date_price.group(4) or m_date_price.group(5)
            p_val = int(raw_p.replace(",", ""))
            if 1 <= m_val <= 12 and 1 <= d_val <= 31 and 6000 <= p_val <= 20000:
                results[f"{y_val}-{m_val:02d}-{d_val:02d}"] = p_val
            continue

        m_day = re.match(r"^(\d{1,2})\s*\([日月火水木金土]\)$", ln)
        if m_day:
            current_day = int(m_day.group(1))
            continue

        m_inline = re.search(r"\b(\d{1,2})\s*\([日月火水木金土]\).*?(?:[¥￥]\s*([\d,]{4,6})|([\d,]{4,6})\s*円)", ln)
        if m_inline:
            d_num = int(m_inline.group(1))
            raw_p = m_inline.group(2) or m_inline.group(3)
            price_num = int(raw_p.replace(",", ""))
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

    return results, price_lines


def main() -> None:
    now = dt.datetime.now(JST)
    for url in CANDIDATE_URLS:
        html = fetch_html(url)
        if not html:
            continue
        print(f"[INFO] HTML length={len(html)}")
        prices, price_lines = extract_prices_and_hints(html, now.year)
        print(f"[RESULT] extracted date-price count={len(prices)}")
        for k in sorted(prices.keys())[:10]:
            print(f"  {k}: ¥{prices[k]:,}")
        if price_lines:
            print("[SAMPLE] 料金が含まれる行の例:")
            for pl in price_lines[:8]:
                print(f"  {pl}")
        if not prices and not price_lines:
            print("[WARN] 料金表記が見つかりませんでした。JS描画または別形式の可能性があります。")
            print("[HINT] 先頭600文字:", repr(html[:600]))


if __name__ == "__main__":
    main()
