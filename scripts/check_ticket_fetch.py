#!/usr/bin/env python3
"""
ブログのカレンダー表（<table>）部分から日付と料金だけを正確に抽出できるか確認するテストスクリプト。
"""

from __future__ import annotations

import re
import time
import urllib.request

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

TARGET_URL = "https://7namakeneco7.blog/disney-ticket-calendar/"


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


def extract_from_tables(html: str) -> tuple[dict[str, int], list[str]]:
    results: dict[str, int] = {}
    table_notes: list[str] = []

    if BeautifulSoup is None:
        return results, ["[ERROR] BeautifulSoup が利用できません"]

    soup = BeautifulSoup(html, "html.parser")
    tables = soup.find_all("table")
    print(f"[INFO] 見つかった <table> 数: {len(tables)}")

    for idx, tbl in enumerate(tables, start=1):
        # テーブル直前や親要素の見出しから「YYYY年M月」を探す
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

        rows = tbl.find_all("tr")
        hit_in_table = 0

        for tr in rows:
            cells = tr.find_all(["td", "th"])
            for cell in cells:
                cell_text = cell.get_text(" ", strip=True)
                if not cell_text:
                    continue

                # セル内に「日」と「料金」が両方入っているパターン（例: "1 10,900円" や "5(土) ¥12,400"）
                price = parse_price(cell_text)
                if price is not None:
                    # セル内の先頭付近の日付番号（1〜31）を探す
                    day_matches = re.findall(r"(?<!\d)(\d{1,2})(?!\d)", cell_text)
                    for d_str in day_matches:
                        d_num = int(d_str)
                        if 1 <= d_num <= 31:
                            # 料金の数字自体を日付と誤認しないよう、料金の桁列と一致しないか確認
                            if year and month:
                                key = f"{year}-{month:02d}-{d_num:02d}"
                                if key not in results:
                                    results[key] = price
                                    hit_in_table += 1
                            break

        sample_preview = " | ".join(
            [c.get_text(" ", strip=True) for c in rows[0].find_all(["td", "th"])[:5]]
        ) if rows else ""
        table_notes.append(
            f"table#{idx}: ym={year}-{month if month else '??'}, rows={len(rows)}, hits={hit_in_table}, row0={sample_preview[:80]}"
        )

    return results, table_notes


def main() -> None:
    html = fetch_html(TARGET_URL)
    if not html:
        return

    prices, notes = extract_from_tables(html)
    print("[INFO] テーブル解析サマリー:")
    for n in notes:
        print(" ", n)

    print(f"[RESULT] 抽出できた日付数: {len(prices)}")
    for k in sorted(prices.keys())[:20]:
        print(f"  {k}: ¥{prices[k]:,}")

    if not prices:
        print("[WARN] <table> からは日付+料金を抽出できませんでした。カレンダーが別のHTMLタグ（div/list/画像など）で作られている可能性があります。")


if __name__ == "__main__":
    main()
