import html as html_lib
import json
import re
import time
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

ALL_ATTRACTIONS = {
    "land": [
        "カリブの海賊",
        "ジャングルクルーズ：ワイルドライフ・エクスペディション",
        "ウエスタンリバー鉄道",
        "魅惑のチキルーム：スティッチ・プレゼンツ“アロハ・エ・コモ・マイ！”",
        "カントリーベア・シアター",
        "ミッキーのフィルハーマジック",
        "ホーンテッドマンション",
        "ビッグサンダー・マウンテン",
        "ビーバーブラザーズのカヌー探険",
        "トムソーヤ島いかだ",
        "スプラッシュ・マウンテン",
        "プーさんのハニーハント",
        "白雪姫と七人のこびと",
        "ピノキオの冒険旅行",
        "ピーターパン空の旅",
        "空飛ぶダンボ",
        "キャッスルカルーセル",
        "イッツ・ア・スモールワールド",
        "アリスのティーパーティー",
        "ミッキーの家とミート・ミッキー",
        "トゥーンパーク",
        "ロジャーラビットのカートゥーンスピン",
        "チップとデールのツリーハウス",
        "ガジェットのゴーコースター",
        "スター・ツアーズ：ザ・アドベンチャーズ・コンティニュー",
        "スティッチ・エンカウンター",
        "バズ・ライトイヤーのアストロブラスター",
        "モンスターズ・インク“ライド＆ゴーシーク！”",
        "美女と野獣“魔法のものがたり”",
        "ベイマックスのハッピーライド",
    ],
    "sea": [
        "ディズニーシー・トランジットスチーマーライン",
        "ヴェネツィアン・ゴンドラ",
        "フォートレス・エクスプロレーション",
        "“レオナルドチャレンジ”",
        "トイ・ストーリー・マニア！",
        "タワー・オブ・テラー",
        "センター・オブ・ジ・アース",
        "海底2万マイル",
        "タートル・トーク",
        "ニモ＆フレンズ・シーライダー",
        "ディズニーシー・エレクトリックレールウェイ",
        "アクアトピア",
        "インディ・ジョーンズ・アドベンチャー：クリスタルスカルの魔宮",
        "レイジングスピリッツ",
        "シンドバッド・ストーリーブック・ヴォヤッジ",
        "ジャスミンのフライングカーペット",
        "キャラバンカルーセル",
        "マジックランプシアター",
        "フランダーのフライングフィッシュコースター",
        "スカットルのスクーター",
        "アリエルのプレイグラウンド",
        "ジャンピン・ジェリーフィッシュ",
        "ブローフィッシュ・バルーンレース",
        "ワールプール",
        "アナとエルサのフローズンジャーニー",
        "ラプンツェルのランタンフェスティバル",
        "ピーターパンのネバーランドアドベンチャー",
        "フェアリー・ティンカーベルのビジーバギー",
        "ミッキー＆フレンズ・グリーティングトレイル",
        "“サルードス・アミーゴス！”グリーティングドック",
        "ヴィレッジ・グリーティングプレイス",
    ],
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
                print(
                    f"[INFO] Fetched {url} (status={status_code}, len={len(body)}, attempt={attempt})",
                    flush=True,
                )
                return body
        except urllib.error.HTTPError as exc:
            print(
                f"[WARN] HTTPError {exc.code} on {url} (attempt={attempt}): {exc.reason}",
                flush=True,
            )
        except (urllib.error.URLError, TimeoutError, Exception) as exc:
            print(
                f"[WARN] Failed to fetch {url} (attempt={attempt}): {exc}",
                flush=True,
            )

        if attempt < retries:
            time.sleep(2)

    return None


def strip_tags_to_lines(raw_html: str) -> list[str]:
    cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw_html, flags=re.S | re.I)
    cleaned = re.sub(r"<[^>]+>", "\n", cleaned)
    cleaned = html_lib.unescape(cleaned)
    lines = [re.sub(r"\s+", " ", line).strip() for line in cleaned.splitlines()]
    return [line for line in lines if line]


def classify_status_and_wait(context_text: str) -> tuple[str, int | None]:
    if re.search(r"(メンテナンス|休止|リハブ)", context_text):
        return "maintenance", None
    if re.search(r"(一時運休|運営中止|シス調|案内休止)", context_text):
        return "suspended", None
    if re.search(r"(案内終了|運営時間外|終了)", context_text):
        return "closed", None

    m = re.search(r"(\d{1,3})\s*分", context_text)
    if m:
        return "normal", int(m.group(1))

    return "closed", None


def parse_park_attractions(park: str, raw_html: str | None) -> tuple[list[dict], str]:
    master_names = ALL_ATTRACTIONS.get(park, [])
    if not raw_html:
        fallback_items = [
            {"attraction_name": name, "status": "closed", "wait_minutes": None}
            for name in master_names
        ]
        return fallback_items, "fallback_no_html"

    lines = strip_tags_to_lines(raw_html)
    found_map: dict[str, tuple[str, int | None]] = {}

    for idx, line in enumerate(lines):
        for name in master_names:
            if name in found_map:
                continue
            if name in line or line == name:
                window = " ".join(lines[idx : min(idx + 5, len(lines))])
                status, wait_min = classify_status_and_wait(window)
                if wait_min is not None or status in ("maintenance", "suspended", "closed"):
                    found_map[name] = (status, wait_min)

    results: list[dict] = []
    for name in master_names:
        if name in found_map:
            status, wait_min = found_map[name]
        else:
            status, wait_min = "closed", None
        results.append({
            "attraction_name": name,
            "status": status,
            "wait_minutes": wait_min,
        })

    matched_count = len(found_map)
    if matched_count == 0:
        parse_mode = "fallback_unmatched"
    elif matched_count < len(master_names):
        parse_mode = "partial_parsed"
    else:
        parse_mode = "parsed"

    print(
        f"[INFO] {park}: matched {matched_count}/{len(master_names)} attractions (mode={parse_mode})",
        flush=True,
    )
    return results, parse_mode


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
        raw_html = fetch_html(url)
        attractions, parse_mode = parse_park_attractions(park, raw_html)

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
            "total_attractions": len(attractions),
            "normal_count": len(normal_waits),
            "avg_wait_normal_minutes": avg_wait_normal,
            "attractions": attractions,
        }
        logs.append(snapshot)

    save_logs(OFFICIAL_LOG_PATH, logs)
    print(f"[DONE] Appended full snapshots at {fetched_at}. Total records: {len(logs)}", flush=True)


if __name__ == "__main__":
    main()
