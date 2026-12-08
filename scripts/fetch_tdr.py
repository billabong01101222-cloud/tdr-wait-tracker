import time
import urllib.request
import urllib.error

TEST_URLS = [
    ("top_page", "https://www.tokyodisneyresort.jp/"),
    ("tdl_top", "https://www.tokyodisneyresort.jp/tdl/"),
    ("tdl_attraction", "https://www.tokyodisneyresort.jp/tdl/attraction.html"),
    ("tds_attraction", "https://www.tokyodisneyresort.jp/tds/attraction.html"),
    ("tdl_realtime", "https://www.tokyodisneyresort.jp/tdl/realtime/attraction.html"),
    ("tds_realtime", "https://www.tokyodisneyresort.jp/tds/realtime/attraction.html"),
]


def probe_url(name: str, url: str, timeout: int = 10) -> None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        "Connection": "close",
    }
    req = urllib.request.Request(url, headers=headers)
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            body = resp.read(2000).decode("utf-8", errors="replace")
            elapsed = round(time.time() - start, 2)
            preview = " ".join(body.split())[:180]
            print(f"[OK] {name}: status={status}, time={elapsed}s, preview={preview}", flush=True)
    except urllib.error.HTTPError as exc:
        elapsed = round(time.time() - start, 2)
        print(f"[HTTP_ERR] {name}: code={exc.code}, reason={exc.reason}, time={elapsed}s", flush=True)
    except Exception as exc:
        elapsed = round(time.time() - start, 2)
        print(f"[ERR] {name}: {type(exc).__name__}: {exc} (time={elapsed}s)", flush=True)


def main() -> None:
    print("=== Starting TDR endpoint probe ===", flush=True)
    for name, url in TEST_URLS:
        probe_url(name, url)
    print("=== Finished TDR endpoint probe ===", flush=True)


if __name__ == "__main__":
    main()
