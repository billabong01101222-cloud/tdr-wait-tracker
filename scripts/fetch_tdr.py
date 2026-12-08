import json
import time
import urllib.request
import urllib.error

QUEUE_TIMES_URLS = {
    "land": "https://queue-times.com/parks/274/queue_times.json",
    "sea": "https://queue-times.com/parks/275/queue_times.json",
}

THEMEPARKS_LIVE_URLS = {
    "land": "https://api.themeparks.wiki/v1/entity/3cc919f1-d16d-43e0-8c3f-1dd269bd1a42/live",
    "sea": "https://api.themeparks.wiki/v1/entity/67b290d5-3478-4f23-b601-2f8fb71ba803/live",
}


def fetch_json(url: str, timeout: int = 12) -> dict | list | None:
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
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        print(f"[HTTP_ERR] {url}: code={exc.code}, reason={exc.reason}", flush=True)
    except Exception as exc:
        print(f"[ERR] {url}: {type(exc).__name__}: {exc}", flush=True)
    return None


def inspect_queue_times(park: str, url: str) -> None:
    print(f"=== [Queue-Times] {park} ({url}) ===", flush=True)
    data = fetch_json(url)
    if not isinstance(data, dict):
        print(f"[WARN] Queue-Times {park}: invalid or empty JSON", flush=True)
        return

    print(f"[KEYS] top-level: {list(data.keys())}", flush=True)
    lands = data.get("lands", [])
    rides = []
    for land in lands:
        land_name = land.get("name", "")
        for ride in land.get("rides", []):
            rides.append((land_name, ride))

    print(f"[COUNT] total rides: {len(rides)}", flush=True)
    if rides:
        print(f"[SAMPLE_RIDE] {json.dumps(rides[0][1], ensure_ascii=False)}", flush=True)

    statuses = set()
    for land_name, ride in rides:
        ride_id = ride.get("id")
        name = ride.get("name")
        is_open = ride.get("is_open")
        wait_time = ride.get("wait_time")
        last_updated = ride.get("last_updated")
        statuses.add(str(is_open))
        print(
            f"  QT | id={ride_id} | name={name!r} | land={land_name!r} | "
            f"is_open={is_open!r} | wait_time={wait_time!r} | last_updated={last_updated!r}",
            flush=True,
        )
    print(f"[DISTINCT_IS_OPEN] {sorted(statuses)}", flush=True)


def inspect_themeparks(park: str, url: str) -> None:
    print(f"=== [ThemeParks.wiki] {park} ({url}) ===", flush=True)
    data = fetch_json(url)
    if not isinstance(data, dict):
        print(f"[WARN] ThemeParks {park}: invalid or empty JSON", flush=True)
        return

    print(f"[KEYS] top-level: {list(data.keys())}", flush=True)
    live_data = data.get("liveData", [])
    print(f"[COUNT] total liveData items: {len(live_data)}", flush=True)

    entity_types = set()
    statuses = set()
    sample_printed = False

    for item in live_data:
        etype = item.get("entityType")
        status = item.get("status")
        entity_types.add(str(etype))
        statuses.add(str(status))
        if etype == "ATTRACTION" and not sample_printed:
            print(f"[SAMPLE_ATTRACTION] {json.dumps(item, ensure_ascii=False)}", flush=True)
            sample_printed = True

    for item in live_data:
        if item.get("entityType") != "ATTRACTION":
            continue
        item_id = item.get("id")
        name = item.get("name")
        status = item.get("status")
        queue = item.get("queue") or {}
        standby = queue.get("STANDBY") if isinstance(queue, dict) else None
        wait_time = standby.get("waitTime") if isinstance(standby, dict) else None
        last_updated = item.get("lastUpdated")
        print(
            f"  TP | id={item_id} | name={name!r} | status={status!r} | "
            f"waitTime={wait_time!r} | queue_keys={list(queue.keys()) if isinstance(queue, dict) else []} | "
            f"lastUpdated={last_updated!r}",
            flush=True,
        )

    print(f"[DISTINCT_ENTITY_TYPES] {sorted(entity_types)}", flush=True)
    print(f"[DISTINCT_STATUSES] {sorted(statuses)}", flush=True)


def main() -> None:
    for park in ("land", "sea"):
        inspect_queue_times(park, QUEUE_TIMES_URLS[park])
        time.sleep(1)
        inspect_themeparks(park, THEMEPARKS_LIVE_URLS[park])
        time.sleep(1)


if __name__ == "__main__":
    main()
