def fetch_html(url: str, timeout: int = 12, retries: int = 2) -> str | None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": "https://www.tokyodisneyresort.jp/",
        "Connection": "close",
    }

    for attempt in range(1, retries + 1):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status_code = getattr(resp, "status", None) or resp.getcode()
                charset = resp.headers.get_content_charset() or "utf-8"
                body = resp.read().decode(charset, errors="replace")
                print(f"[INFO] Fetched {url} (status={status_code}, len={len(body)}, attempt={attempt})")
                return body
        except urllib.error.HTTPError as exc:
            print(f"[WARN] HTTPError {exc.code} on {url} (attempt={attempt}): {exc.reason}")
        except (urllib.error.URLError, TimeoutError, Exception) as exc:
            print(f"[WARN] Failed to fetch {url} (attempt={attempt}): {exc}")

        if attempt < retries:
            time.sleep(2)

    return None
