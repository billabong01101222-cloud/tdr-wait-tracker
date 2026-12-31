import json
import statistics
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
import urllib.request
import urllib.error

JST = timezone(timedelta(hours=9))
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
WAIT_TIME_LOG_PATH = DATA_DIR / "wait_time_logs.json"
DISPLAY_DATA_PATH = DATA_DIR / "display_data.json"
DAILY_SUMMARY_PATH = DATA_DIR / "daily_summary.json"

QUEUE_TIMES_URLS = {
    "land": "https://queue-times.com/parks/274/queue_times.json",
    "sea": "https://queue-times.com/parks/275/queue_times.json",
}

THEMEPARKS_LIVE_URLS = {
    "land": "https://api.themeparks.wiki/v1/entity/3cc919f1-d16d-43e0-8c3f-1dd269bd1a42/live",
    "sea": "https://api.themeparks.wiki/v1/entity/67b290d5-3478-4f23-b601-2f8fb71ba803/live",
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

NAME_TO_JP = {
    "land": {
        "Pirates of the Caribbean": "カリブの海賊",
        "Jungle Cruise: Wildlife Expeditions": "ジャングルクルーズ：ワイルドライフ・エクスペディション",
        "Western River Railroad": "ウエスタンリバー鉄道",
        "The Enchanted Tiki Room: Stitch Presents “Aloha E Komo Mai!”": "魅惑のチキルーム：スティッチ・プレゼンツ“アロハ・エ・コモ・マイ！”",
        "Country Bear Theater": "カントリーベア・シアター",
        "Mickey's PhilharMagic": "ミッキーのフィルハーマジック",
        "Haunted Mansion “Holiday Nightmare”": "ホーンテッドマンション",
        "Big Thunder Mountain": "ビッグサンダー・マウンテン",
        "Beaver Brothers Explorer Canoes": "ビーバーブラザーズのカヌー探険",
        "Tom Sawyer Island Rafts": "トムソーヤ島いかだ",
        "Splash Mountain": "スプラッシュ・マウンテン",
        "Pooh's Hunny Hunt": "プーさんのハニーハント",
        "Snow White's Adventures": "白雪姫と七人のこびと",
        "Pinocchio's Daring Journey": "ピノキオの冒険旅行",
        "Peter Pan's Flight": "ピーターパン空の旅",
        "Dumbo The Flying Elephant": "空飛ぶダンボ",
        "Castle Carrousel": "キャッスルカルーセル",
        "“it's a small world”": "イッツ・ア・スモールワールド",
        "Alice's Tea Party": "アリスのティーパーティー",
        "Toon Park": "トゥーンパーク",
        "Roger Rabbit's Car Toon Spin": "ロジャーラビットのカートゥーンスピン",
        "Chip 'n Dale's Treehouse": "チップとデールのツリーハウス",
        "Gadget's Go Coaster": "ガジェットのゴーコースター",
        "Star Tours: The Adventures Continue": "スター・ツアーズ：ザ・アドベンチャーズ・コンティニュー",
        "Stitch Encounter": "スティッチ・エンカウンター",
        "Monsters, Inc. Ride & Go Seek!": "モンスターズ・インク“ライド＆ゴーシーク！”",
        "Enchanted Tale of Beauty and the Beast": "美女と野獣“魔法のものがたり”",
        "The Happy Ride with Baymax": "ベイマックスのハッピーライド",
    },
    "sea": {
        "DisneySea Transit Steamer Line (American Waterfront)": "ディズニーシー・トランジットスチーマーライン",
        "DisneySea Transit Steamer Line (Lost River Delta)": "ディズニーシー・トランジットスチーマーライン",
        "DisneySea Transit Steamer Line (Mediterranean Harbor)": "ディズニーシー・トランジットスチーマーライン",
        "Venetian Gondolas": "ヴェネツィアン・ゴンドラ",
        "Fortress Explorations": "フォートレス・エクスプロレーション",
        "The Leonardo Challenge": "“レオナルドチャレンジ”",
        "Toy Story Mania!": "トイ・ストーリー・マニア！",
        "Tower of Terror": "タワー・オブ・テラー",
        "Journey to the Center of the Earth": "センター・オブ・ジ・アース",
        "20,000 Leagues Under the Sea": "海底2万マイル",
        "Turtle Talk": "タートル・トーク",
        "Nemo & Friends SeaRider": "ニモ＆フレンズ・シーライダー",
        "DisneySea Electric Railway (American Waterfront)": "ディズニーシー・エレクトリックレールウェイ",
        "DisneySea Electric Railway (Port Discovery)": "ディズニーシー・エレクトリックレールウェイ",
        "Indiana Jones Adventure®: Temple of the Crystal Skull": "インディ・ジョーンズ・アドベンチャー：クリスタルスカルの魔宮",
        "Raging Spirits": "レイジングスピリッツ",
        "Sindbad's Storybook Voyage": "シンドバッド・ストーリーブック・ヴォヤッジ",
        "Jasmine's Flying Carpets": "ジャスミンのフライングカーペット",
        "Caravan Carousel": "キャラバンカルーセル",
        "The Magic Lamp Theater": "マジックランプシアター",
        "Flounder's Flying Fish Coaster": "フランダーのフライングフィッシュコースター",
        "Scuttle's Scooters": "スカットルのスクーター",
        "Ariel's Playground": "アリエルのプレイグラウンド",
        "Jumpin' Jellyfish": "ジャンピン・ジェリーフィッシュ",
        "Blowfish Balloon Race": "ブローフィッシュ・バルーンレース",
        "The Whirlpool": "ワールプール",
        "Anna and Elsa's Frozen Journey": "アナとエルサのフローズンジャーニー",
        "Rapunzel's Lantern Festival": "ラプンツェルのランタンフェスティバル",
        "Peter Pan's Never Land Adventure": "ピーターパンのネバーランドアドベンチャー",
        "Fairy Tinker Bell's Busy Buggies": "フェアリー・ティンカーベルのビジーバギー",
    },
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


def fetch_json(url: str, timeout: int = 12, retries: int = 2) -> dict | None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, */*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9,ja;q=0.8",
        "Connection": "close",
    }

    for attempt in range(1, retries + 1):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    print(f"[INFO] Fetched JSON {url} (attempt={attempt})", flush=True)
                    return parsed
        except urllib.error.HTTPError as exc:
            print(f"[WARN] HTTPError {exc.code} on {url} (attempt={attempt}): {exc.reason}", flush=True)
        except Exception as exc:
            print(f"[WARN] Failed JSON {url} (attempt={attempt}): {type(exc).__name__}: {exc}", flush=True)

        if attempt < retries:
            time.sleep(2)

    return None


def parse_queue_times(park: str, data: dict | None) -> dict[str, dict] | None:
    if not isinstance(data, dict):
        return None

    name_map = NAME_TO_JP.get(park, {})
    grouped: dict[str, list[dict]] = {}

    for land in data.get("lands", []):
        for ride in land.get("rides", []):
            raw_name = ride.get("name")
            jp_name = name_map.get(raw_name)
            if not jp_name:
                continue

            is_open = bool(ride.get("is_open"))
            wait_raw = ride.get("wait_time")
            wait_val = int(wait_raw) if isinstance(wait_raw, (int, float)) else None

            if is_open and wait_val is not None and wait_val >= 0:
                status = "normal"
                wait_min = wait_val
            else:
                status = "closed"
                wait_min = None

            grouped.setdefault(jp_name, []).append({
                "status": status,
                "wait_minutes": wait_min,
                "raw_name": raw_name,
                "last_updated": ride.get("last_updated"),
            })

    if not grouped:
        return None

    result: dict[str, dict] = {}
    for jp_name, entries in grouped.items():
        normal_entries = [e for e in entries if e["status"] == "normal" and e["wait_minutes"] is not None]
        if normal_entries:
            waits = [e["wait_minutes"] for e in normal_entries]
            result[jp_name] = {
                "status": "normal",
                "wait_minutes": int(round(statistics.median(waits))),
                "last_updated": normal_entries[0].get("last_updated"),
            }
        else:
            result[jp_name] = {
                "status": "closed",
                "wait_minutes": None,
                "last_updated": entries[0].get("last_updated"),
            }

    return result


def map_themeparks_status(tp_status: str | None, wait_val: int | None) -> tuple[str, int | None]:
    st = (tp_status or "").upper()
    if st == "OPERATING":
        if wait_val is not None and wait_val >= 0:
            return "normal", wait_val
        return "normal", None
    if st in ("REFURBISHMENT", "MAINTENANCE"):
        return "maintenance", None
    if st in ("DOWN", "TEMPORARILY_CLOSED", "SUSPENDED"):
        return "suspended", None
    return "closed", None


def parse_themeparks(park: str, data: dict | None) -> dict[str, dict] | None:
    if not isinstance(data, dict):
        return None

    live_data = data.get("liveData")
    if not isinstance(live_data, list):
        return None

    name_map = NAME_TO_JP.get(park, {})
    grouped: dict[str, list[dict]] = {}

    for item in live_data:
        if item.get("entityType") != "ATTRACTION":
            continue
        raw_name = item.get("name")
        jp_name = name_map.get(raw_name)
        if not jp_name:
            continue

        queue = item.get("queue") if isinstance(item.get("queue"), dict) else {}
        standby = queue.get("STANDBY") if isinstance(queue.get("STANDBY"), dict) else {}
        wait_raw = standby.get("waitTime")
        wait_val = int(wait_raw) if isinstance(wait_raw, (int, float)) else None

        status, wait_min = map_themeparks_status(item.get("status"), wait_val)
        grouped.setdefault(jp_name, []).append({
            "status": status,
            "wait_minutes": wait_min,
            "raw_name": raw_name,
            "raw_status": item.get("status"),
            "last_updated": item.get("lastUpdated"),
        })

    if not grouped:
        return None

    result: dict[str, dict] = {}
    for jp_name, entries in grouped.items():
        normal_entries = [e for e in entries if e["status"] == "normal"]
        if normal_entries:
            waits = [e["wait_minutes"] for e in normal_entries if e["wait_minutes"] is not None]
            result[jp_name] = {
                "status": "normal",
                "wait_minutes": int(round(statistics.median(waits))) if waits else None,
                "last_updated": normal_entries[0].get("last_updated"),
            }
        else:
            statuses = [e["status"] for e in entries]
            if "suspended" in statuses:
                chosen = "suspended"
            elif "maintenance" in statuses:
                chosen = "maintenance"
            else:
                chosen = "closed"
            result[jp_name] = {
                "status": chosen,
                "wait_minutes": None,
                "last_updated": entries[0].get("last_updated"),
            }

    return result


def combine_attraction_data(
    jp_name: str,
    qt_item: dict | None,
    tp_item: dict | None,
    any_source_available: bool,
) -> dict:
    if not any_source_available:
        return {
            "attraction_name": jp_name,
            "status": "closed",
            "wait_minutes": None,
            "sources": [],
            "source_count": 0,
            "wait_min": None,
            "wait_max": None,
            "wait_spread": None,
            "source_details": {
                "queue_times": qt_item,
                "themeparks": tp_item,
            },
        }

    source_entries: list[tuple[str, dict]] = []
    if qt_item is not None:
        source_entries.append(("queue_times", qt_item))
    if tp_item is not None:
        source_entries.append(("themeparks", tp_item))

    normal_waits: list[int] = []
    normal_sources: list[str] = []
    non_normal_statuses: list[str] = []

    for src_name, item in source_entries:
        st = item.get("status")
        wm = item.get("wait_minutes")
        if st == "normal":
            normal_sources.append(src_name)
            if isinstance(wm, int):
                normal_waits.append(wm)
        else:
            if st:
                non_normal_statuses.append(st)

    if normal_waits:
        med_wait = round(statistics.median(normal_waits), 1)
        if float(med_wait).is_integer():
            med_wait = int(med_wait)
        w_min = min(normal_waits)
        w_max = max(normal_waits)
        w_spread = w_max - w_min
        return {
            "attraction_name": jp_name,
            "status": "normal",
            "wait_minutes": med_wait,
            "sources": normal_sources,
            "source_count": len(normal_waits),
            "wait_min": w_min,
            "wait_max": w_max,
            "wait_spread": w_spread,
            "source_details": {
                "queue_times": qt_item,
                "themeparks": tp_item,
            },
        }

    if "suspended" in non_normal_statuses:
        final_status = "suspended"
    elif "maintenance" in non_normal_statuses:
        final_status = "maintenance"
    else:
        final_status = "closed"

    available_sources = [src for src, _ in source_entries]
    return {
        "attraction_name": jp_name,
        "status": final_status,
        "wait_minutes": None,
        "sources": available_sources,
        "source_count": 0,
        "wait_min": None,
        "wait_max": None,
        "wait_spread": None,
        "source_details": {
            "queue_times": qt_item,
            "themeparks": tp_item,
        },
    }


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
        json.dump(logs, f, ensure_ascii=False, separators=(",", ":"))


def compact_snapshot(snapshot: dict) -> dict:
    return {
        "fetched_at": snapshot.get("fetched_at"),
        "park": snapshot.get("park"),
        "attractions": [
            {
                "attraction_name": item.get("attraction_name"),
                "status": item.get("status"),
                "wait_minutes": item.get("wait_minutes"),
            }
            for item in snapshot.get("attractions", [])
        ],
    }


def build_display_data(logs: list[dict], now: datetime) -> list[dict]:
    """Keep detailed recent data and hourly history so the page stays light."""
    merged: dict[tuple[str, str], dict] = {}
    for snapshot in logs:
        fetched_at = snapshot.get("fetched_at")
        park = snapshot.get("park")
        if fetched_at and park:
            merged[(fetched_at, park)] = compact_snapshot(snapshot)

    cutoff = now - timedelta(days=92)
    recent_cutoff = now - timedelta(days=7)
    selected: dict[tuple[str, str], dict] = {}
    latest_by_park: dict[str, tuple[datetime, dict]] = {}

    for snapshot in merged.values():
        try:
            fetched = datetime.fromisoformat(snapshot["fetched_at"])
        except (TypeError, ValueError):
            continue
        if fetched < cutoff:
            continue
        park = snapshot["park"]
        if park not in latest_by_park or fetched > latest_by_park[park][0]:
            latest_by_park[park] = (fetched, snapshot)
        if fetched >= recent_cutoff:
            key = (snapshot["fetched_at"], park)
        else:
            hour_key = fetched.replace(minute=0, second=0, microsecond=0).isoformat()
            key = (hour_key, park)
        current = selected.get(key)
        if current is None or snapshot["fetched_at"] > current["fetched_at"]:
            selected[key] = snapshot

    for fetched, snapshot in latest_by_park.values():
        selected[(snapshot["fetched_at"], snapshot["park"])] = snapshot
    return sorted(selected.values(), key=lambda item: (item["fetched_at"], item["park"]))


def congestion_rate(snapshot: dict) -> float:
    waits = [
        item["wait_minutes"]
        for item in snapshot.get("attractions", [])
        if item.get("status") == "normal" and isinstance(item.get("wait_minutes"), (int, float))
    ]
    if not waits:
        return 0.0
    coefficient = 0.052 if snapshot.get("park") == "sea" else 0.068
    count_factor = 0.9 + min(len(waits), 30) * 0.008
    return round(min(95.0, sum(waits) * coefficient * count_factor), 1)


def build_daily_summary(logs: list[dict]) -> list[dict]:
    grouped: dict[tuple[str, str], list[float]] = {}
    for snapshot in logs:
        fetched_at = snapshot.get("fetched_at", "")
        park = snapshot.get("park")
        rate = congestion_rate(snapshot)
        if len(fetched_at) >= 10 and park and rate > 0:
            grouped.setdefault((fetched_at[:10], park), []).append(rate)
    return [
        {
            "date": date,
            "park": park,
            "average_congestion_rate": round(statistics.mean(rates), 1),
            "max_congestion_rate": round(max(rates), 1),
            "samples": len(rates),
        }
        for (date, park), rates in sorted(grouped.items())
    ]


def main() -> None:
    now_jst = datetime.now(JST)
    fetched_at = now_jst.isoformat(timespec="seconds")
    date_str = now_jst.strftime("%Y-%m-%d")
    weekday_ja = WEEKDAY_NAMES_JA[now_jst.weekday()]
    season = get_season(now_jst.month)

    logs = load_existing_logs(WAIT_TIME_LOG_PATH)
    logs.extend(load_existing_logs(DISPLAY_DATA_PATH))

    for park in ("land", "sea"):
        qt_raw = fetch_json(QUEUE_TIMES_URLS[park])
        time.sleep(1)
        tp_raw = fetch_json(THEMEPARKS_LIVE_URLS[park])

        qt_map = parse_queue_times(park, qt_raw)
        tp_map = parse_themeparks(park, tp_raw)

        any_source_available = (qt_map is not None) or (tp_map is not None)
        master_names = ALL_ATTRACTIONS.get(park, [])

        attractions = [
            combine_attraction_data(
                jp_name=name,
                qt_item=qt_map.get(name) if qt_map else None,
                tp_item=tp_map.get(name) if tp_map else None,
                any_source_available=any_source_available,
            )
            for name in master_names
        ]

        if not any_source_available:
            collection_mode = "fallback_no_data"
        elif (qt_map is not None) and (tp_map is not None):
            collection_mode = "multi_source_parsed"
        else:
            collection_mode = "single_source_parsed"

        normal_waits = [
            item["wait_minutes"]
            for item in attractions
            if item.get("status") == "normal" and isinstance(item.get("wait_minutes"), (int, float))
        ]
        avg_wait_minutes = round(sum(normal_waits) / len(normal_waits), 1) if normal_waits else None

        spreads = [
            item["wait_spread"]
            for item in attractions
            if isinstance(item.get("wait_spread"), (int, float))
        ]
        avg_wait_spread = round(sum(spreads) / len(spreads), 1) if spreads else None

        active_sources = []
        if qt_map is not None:
            active_sources.append("queue_times")
        if tp_map is not None:
            active_sources.append("themeparks")

        snapshot = {
            "fetched_at": fetched_at,
            "date": date_str,
            "month": now_jst.month,
            "hour": now_jst.hour,
            "day_of_week": weekday_ja,
            "is_weekend": now_jst.weekday() >= 5,
            "season": season,
            "park": park,
            "source_type": "external_multi_source",
            "active_sources": active_sources,
            "collection_mode": collection_mode,
            "total_attractions": len(attractions),
            "normal_count": len(normal_waits),
            "avg_wait_minutes": avg_wait_minutes,
            "avg_wait_spread": avg_wait_spread,
            "attractions": attractions,
        }
        logs.append(snapshot)
        print(
            f"[INFO] {park}: mode={collection_mode}, active_sources={active_sources}, "
            f"normal={len(normal_waits)}/{len(attractions)}",
            flush=True,
        )
        time.sleep(1)

    display_data = build_display_data(logs, now_jst)
    daily_summary = build_daily_summary(logs)
    save_logs(DISPLAY_DATA_PATH, display_data)
    DAILY_SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    with DAILY_SUMMARY_PATH.open("w", encoding="utf-8") as f:
        json.dump(daily_summary, f, ensure_ascii=False, separators=(",", ":"))
    print(
        f"[DONE] Display records: {len(display_data)}, daily summaries: {len(daily_summary)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
