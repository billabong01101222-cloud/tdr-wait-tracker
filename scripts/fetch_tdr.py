import json
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path
import urllib.request
import urllib.error

JST = timezone(timedelta(hours=9))
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OFFICIAL_LOG_PATH = DATA_DIR / "official_logs.json"

TDR_URLS = {
    "land": "https://www.tokyodisneyresort.jp/tdl/attraction.html",
    "sea": "https://www.tokyodisneyresort.jp/tds/attraction.html",
}

WEEKDAY_NAMES_JA = ["月", "火", "水", "木", "金", "土", "日"]


def get_season(month: int) -> str:
    if month in (3, 4, 5):
        return "spring"
    if month in (6, 7, 8):
        return "summer"
    if month in (9, 10, 11):
        return "autumn"
    return "winter"


def fetch_html(url: str, timeout: int = 20) -> str | None:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "ja-JP,ja;q=0.9,en;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            charset = resp.headers.get_content_charset() or "utf-8"
            return resp.read().decode(charset, errors="replace")
    except (urllib.error.URLError, TimeoutError, Exception) as exc:
        print(f"[WARN] Failed to fetch {url}: {exc}")
        return None


def parse_park_attractions(park: str, html: str | None) -> tuple[list[dict], str]:
    """
    公式HTMLからアトラクション待ち時間を抽出する枠組み。
    公式ページの構造変更やJS描画等で抽出できない場合は、
    テスト/初期検証用のサンプルデータを返す。
    """
    # TODO: 実際の公式HTML/API構造に合わせてパース処理を実装・調整する
    # status の仕様:
    #   "normal"      -> wait_minutes は int（混雑率計算の対象）
    #   "maintenance" -> wait_minutes は None（混雑率計算から除外）
    #   "suspended"   -> wait_minutes は None（混雑率計算から除外）
    #   "closed"      -> wait_minutes は None（混雑率計算から除外）
    sample_by_park = {
        "land": [
            {"attraction_name": "プーさんのハニーハント", "status": "normal", "wait_minutes": 45},
            {"attraction_name": "美女と野獣“魔法のものがたり”", "status": "normal", "wait_minutes": 70},
            {"attraction_name": "ホーンテッドマンション", "status": "maintenance", "wait_minutes": None},
        ],
        "sea": [
            {"attraction_name": "ソアリン：ファンタスティック・フライト", "status": "normal", "wait_minutes": 80},
            {"attraction_name": "タワー・オブ・テラー", "status": "normal", "wait_minutes": 50},
            {"attraction_name": "海底2万マイル", "status": "closed", "wait_minutes": None},
        ],
    }

    if html:
        print(f"[INFO] Fetched HTML for {park} (length={len(html)}). Using placeholder parser for initial test.")
    else:
        print(f"[INFO] HTML unavailable for {park}. Using placeholder data for initial test.")

    return sample_by_park[park], "placeholder_test"


def load_existing_logs(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        content = f.read().strip()
        if not content:
            return []
        data = json.loads(content)
        return data if isinstance(data, list) else []


def save_logs(path: Path, logs: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)


def main() -> None:
    now_jst = datetime.now(JST)
    fetched_at = now_jst.isoformat(timespec="seconds")
    date_str = now_jst.strftime("%Y-%m-%d")
    weekday_ja = WEEKDAY_NAMES_JA[now_jst.weekday()]
    season = get_season(now_jst.month)

    logs = load_existing_logs(OFFICIAL_LOG_PATH)

    for park, url in TDR_URLS.items():
        html = fetch_html(url)
        attractions, parse_mode = parse_park_attractions(park, html)

        # 稼働中（normal）のみで混雑率（%）の元になる平均待ち時間を算出（非稼働は除外）
        normal_waits = [
            item["wait_minutes"]
            for item in attractions
            if item.get("status") == "normal" and isinstance(item.get("wait_minutes"), (int, float))
        ]
        avg_wait_normal = round(sum(normal_waits) / len(normal_waits), 1) if normal_waits else None

        snapshot = {
            "fetched_at": fetched_at,
            "date": date_str,
            "month": now_jst.month,
            "hour": now_jst.hour,
            "day_of_week": weekday_ja,
            "is_weekend": now_jst.weekday() >= 5,
            "season": season,
            "park": park,
            "source_type": "official",
            "parse_mode": parse_mode,
            "normal_count": len(normal_waits),
            "avg_wait_normal_minutes": avg_wait_normal,
            "attractions": attractions,
        }
        logs.append(snapshot)

    save_logs(OFFICIAL_LOG_PATH, logs)
    print(f"[DONE] Appended snapshots at {fetched_at}. Total records: {len(logs)}")


if __name__ == "__main__":
    main()
