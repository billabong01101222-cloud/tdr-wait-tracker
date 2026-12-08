import json
import time
import urllib.request
import urllib.error

TEST_ENDPOINTS = [
    # 1. ThemeParks.wiki API（JSONでディズニー系のID・ライブデータを確認）
    ("themeparks_destinations", "https://api.themeparks.wiki/v1/destinations"),
    # 2. Queue-Times（東京ディズニーランド / シーのページ・JSON確認）
    ("queuetimes_tdl_html", "https://queue-times.com/parks/274/queue_times"),
    ("queuetimes_tds_html", "https://queue-times.com/parks/275/queue_times"),
    ("queuetimes_tdl_json", "https://queue-times.com/parks/274/queue_times.json"),
    ("queuetimes_tds_json", "https://queue-times.com/parks/275/queue_times.json"),
    # 3. 日本語待ち時間系サイト候補
    ("disneywait_tdl", "https://disney-wait.com/land/"),
    ("disneywait_tds", "https://disney-wait.com/sea/"),
]


def probe_endpoint(name: str, url: str, timeout: int = 12) -> str | None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
        "Accept-Language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        "Connection": "close",
    }
    req = urllib.request.Request(url, headers=headers)
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read().decode("utf-8", errors="replace")
            elapsed = round(time.time() - start, 2)
            preview = " ".join(raw.split())[:160]
            print(
                f"[OK] {name}: status={status}, len={len(raw)}, "
                f"type={content_type}, time={elapsed}s, preview={preview}",
                flush=True,
            )
            return raw
    except urllib.error.HTTPError as exc:
        elapsed = round(time.time() - start, 2)
        print(
            f"[HTTP_ERR] {name}: code={exc.code}, reason={exc.reason}, time={elapsed}s",
            flush=True,
        )
    except Exception as exc:
        elapsed = round(time.time() - start, 2)
        print(
            f"[ERR] {name}: {type(exc).__name__}: {exc} (time={elapsed}s)",
            flush=True,
        )
    return None


def check_themeparks_tokyo(destinations_raw: str | None) -> None:
    if not destinations_raw:
        return
    try:
        data = json.loads(destinations_raw)
        destinations = data.get("destinations", [])
        tokyo_parks = []
        for dest in destinations:
            dest_name = dest.get("name", "")
            if "Tokyo" in dest_name or "Disney" in dest_name:
                for park in dest.get("parks", []):
                    if "Tokyo" in park.get("name", "") or "Tokyo" in dest_name:
                        tokyo_parks.append((park.get("name"), park.get("id")))

        print(f"[INFO] ThemeParks.wiki Tokyo parks found: {tokyo_parks}", flush=True)
        for park_name, park_id in tokyo_parks[:2]:
            if park_id:
                live_url = f"https://api.themeparks.wiki/v1/entity/{park_id}/live"
                probe_endpoint(f"themeparks_live_{park_name}", live_url)
    except Exception as exc:
        print(f"[WARN] Failed to parse ThemeParks destinations JSON: {exc}", flush=True)


def main() -> None:
    print("=== Starting 3-source probe ===", flush=True)
    destinations_raw = None
    for name, url in TEST_ENDPOINTS:
        raw = probe_endpoint(name, url)
        if name == "themeparks_destinations":
            destinations_raw = raw
        time.sleep(1)

    check_themeparks_tokyo(destinations_raw)
    print("=== Finished 3-source probe ===", flush=True)


if __name__ == "__main__":
    main()
