#!/usr/bin/env python3
"""Build the small, auditable seed dataset for the first UI milestone.

This is intentionally not the production pipeline. It fetches a bounded set of
public Billboard JAPAN pages, keeps the original HTML in .cache/ for inspection,
and emits compact JSON files that the Vue app can load without a backend.

Run:
    python scripts/fetch_seed_data.py

The generated files are committed so `npm run dev` works offline.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import time
import unicodedata
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "billboard"
DATA = ROOT / "src" / "data"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
CHART_DATES = [
    "2026-10-21",
    "2026-10-28",
    "2026-11-04",
    "2026-11-11",
    "2026-11-18",
    "2026-11-25",
    "2026-12-02",
    "2026-12-09",
]
CHART_URL = "https://www.billboard-japan.com/charts/detail?a=hot100"
SPECIAL_URL = "https://www.billboard-japan.com/special/detail/5087"


def fetch(url: str, filename: str) -> str:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / filename
    if path.exists() and path.stat().st_size > 20_000:
        return path.read_text(encoding="utf-8", errors="replace")
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "ja,en;q=0.8",
            "Connection": "close",
        },
    )
    last_error: Exception | None = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                body = response.read().decode("utf-8", errors="replace")
            path.write_text(body, encoding="utf-8")
            time.sleep(1.0)
            return body
        except Exception as error:  # network resets are common on this host
            last_error = error
            time.sleep(3 + attempt * 4)
    raise RuntimeError(f"failed to fetch {url}: {last_error}")


def plain(fragment: str) -> str:
    text = re.sub(r"<br\s*/?>", " ", fragment, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).lower()
    return re.sub(r"[\s・･\-—–_/]+", "", value)


def song_id(title: str, artist: str) -> str:
    digest = hashlib.sha1(f"{norm(title)}::{norm(artist)}".encode()).hexdigest()
    return f"s_{digest[:10]}"


def parse_chart(page: str, url: str) -> dict[str, Any]:
    date_match = re.search(r"(\d{4})/(\d{2})/(\d{2}) 公開", page)
    if not date_match:
        raise ValueError(f"chart date not found: {url}")
    date = "-".join(date_match.groups())
    rows: list[dict[str, Any]] = []
    for rank_text, block in re.findall(
        r'<tr class="rank(\d+)"[^>]*>(.*?)</tr>', page, flags=re.S
    ):
        rank = int(rank_text)
        if rank > 100:
            continue
        rank_cell = re.search(
            r'<td headers="rank"[^>]*>(.*?)</td>', block, flags=re.S
        )
        rank_html = rank_cell.group(1) if rank_cell else block
        prev_match = re.search(
            r'<span class="(up|down|cont|new)">([^<]*)</span>', rank_html
        )
        previous: int | None = None
        is_new = False
        if prev_match:
            state, value = prev_match.groups()
            if state == "new":
                is_new = True
            elif state == "cont":
                previous = rank
            elif value.strip():
                previous = int(value.strip())

        title_match = re.search(
            r'<p class="musuc_title">\s*(.*?)\s*</p>', block, flags=re.S
        )
        title = plain(title_match.group(1)) if title_match else ""
        artist_match = re.search(
            r'<p class="artist_name">(.*?)</p>', block, flags=re.S
        )
        artist = plain(artist_match.group(1)) if artist_match else ""

        weeks_match = re.search(r"チャートイン：(\d+)", block)
        if weeks_match:
            weeks = int(weeks_match.group(1))
        else:
            weeks_cell = re.search(
                r'<td headers="times"[^>]*>\s*(\d+)\s*</td>', block
            )
            weeks = int(weeks_cell.group(1)) if weeks_cell else None

        points = None
        score_table = re.search(
            r'<div class="scoreTable">(.*?)</div>', block, flags=re.S
        )
        if score_table:
            score = re.search(r'<p class="num">([\d,]+)</p>', score_table.group(1))
            if score:
                points = int(score.group(1).replace(",", ""))

        jacket_match = re.search(r'<img src="([^"]+)"', block)
        jacket = jacket_match.group(1) if jacket_match else None

        rows.append(
            {
                "rank": rank,
                "previous_rank": previous,
                "delta": (previous - rank) if previous is not None else None,
                "is_new": is_new,
                "weeks_on_chart": weeks,
                "title": title,
                "artist": artist,
                "points": points,
                "jacket": jacket,
                "id": song_id(title, artist),
            }
        )
    rows.sort(key=lambda item: item["rank"])
    if len(rows) != 100:
        raise ValueError(f"expected 100 rows at {date}, got {len(rows)}")
    return {"date": date, "url": url, "entries": rows}


def build_history(charts: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    dates = [chart["date"] for chart in charts]
    songs: dict[str, dict[str, Any]] = {}
    for index, chart in enumerate(charts):
        for entry in chart["entries"]:
            key = entry["id"]
            record = songs.setdefault(
                key,
                {
                    "id": key,
                    "title": entry["title"],
                    "artist": entry["artist"],
                    "ranks": [None] * len(dates),
                    "points": [None] * len(dates),
                    "weeks_seen": [None] * len(dates),
                },
            )
            record["ranks"][index] = entry["rank"]
            record["points"][index] = entry["points"]
            record["weeks_seen"][index] = entry["weeks_on_chart"]
    for record in songs.values():
        ranks = record["ranks"]
        points = record["points"]
        present = [i for i, value in enumerate(ranks) if value is not None]
        record["first_date"] = dates[present[0]] if present else None
        record["last_date"] = dates[present[-1]] if present else None
        record["peak"] = min((ranks[i] for i in present), default=None)
        record["latest_rank"] = ranks[present[-1]] if present else None
        record["weeks_on_chart"] = (
            record["weeks_seen"][present[-1]] if present else None
        )
        record["points_available_weeks"] = sum(value is not None for value in points)
        record["points_max"] = max(
            (value for value in points if value is not None), default=None
        )
        record["has_history"] = bool(present)
        record["is_new"] = bool(present and record["latest_rank"] is not None and record["weeks_on_chart"] == 1)
    return songs


def parse_special(page: str) -> list[dict[str, Any]]:
    text = re.sub(r"<br\s*/?>", "\n", page, flags=re.I)
    text = re.sub(r"<[^>]+>", "\n", text)
    text = html.unescape(text)
    artist: str | None = None
    items: list[tuple[str, str, int]] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        artist_match = re.match(r"^◆(.+)$", line)
        if artist_match:
            artist = artist_match.group(1).strip()
            continue
        song_match = re.match(r"^「(.+)」(\d+)億回$", line)
        if song_match and artist:
            items.append((artist, song_match.group(1).strip(), int(song_match.group(2))))
    best: dict[tuple[str, str], int] = {}
    for artist_name, title, threshold in items:
        key = (artist_name, title)
        best[key] = max(best.get(key, 0), threshold)
    return [
        {
            "id": song_id(title, artist_name),
            "title": title,
            "artist": artist_name,
            "highest": threshold,
        }
        for (artist_name, title), threshold in best.items()
    ]


FEATURED = [
    {
        "title": "AIZO",
        "artist": "King Gnu",
        "threshold": 1,
        "weeks": 14,
        "date": "2026-04-15",
        "regime": "S3",
        "cohort": "new_release",
        "news_id": "160334",
        "official_text": "チャートイン14週目での記録",
    },
    {
        "title": "あぁ、もう。",
        "artist": "Saucy Dog",
        "threshold": 1,
        "weeks": 64,
        "date": "2023-03-15",
        "regime": "S2",
        "cohort": "new_release",
        "news_id": "122872",
        "official_text": "チャートイン64週目での記録",
    },
    {
        "title": "スターマイン",
        "artist": "Da-iCE",
        "threshold": 1,
        "weeks": 35,
        "date": "2023-06-28",
        "regime": "S2",
        "cohort": "new_release",
        "news_id": "126874",
        "official_text": "チャートイン35週目の記録",
    },
    {
        "title": "黄色",
        "artist": "back number",
        "threshold": 1,
        "weeks": 115,
        "date": "2023-12-13",
        "regime": "S2",
        "cohort": "catalog",
        "news_id": "132661",
        "official_text": "チャートイン115週目",
    },
    {
        "title": "アイドル",
        "artist": "YOASOBI",
        "threshold": 1,
        "weeks": 5,
        "date": "2023-05-17",
        "regime": "S2",
        "cohort": "new_release",
        "news_id": "125231",
        "official_text": "チャートイン5週目での1億回突破",
    },
    {
        "title": "APT.",
        "artist": "ROSÉ & Bruno Mars",
        "status_artist": "ロゼ ＆ ブルーノ・マーズ",
        "threshold": 1,
        "weeks": 10,
        "date": "2025-01-08",
        "regime": "S2",
        "cohort": "new_release",
        "news_id": "145104",
        "official_text": "チャートイン10週目での記録",
    },
    {
        "title": "怪獣の花唄",
        "artist": "Vaundy",
        "threshold": 9,
        "weeks": 216,
        "date": "2025-03-12",
        "regime": "S2",
        "cohort": "catalog",
        "news_id": "147289",
        "official_text": "チャートイン216週目での突破",
    },
    {
        "title": "ガーデン",
        "artist": "藤井 風",
        "threshold": 1,
        "weeks": 37,
        "date": "2024-02-14",
        "regime": "S2",
        "cohort": "catalog",
        "news_id": "134582",
        "official_text": "チャートイン37週目での記録",
    },
    {
        "title": "不可幸力",
        "artist": "Vaundy",
        "threshold": 1,
        "weeks": 40,
        "date": "2021-05-26",
        "regime": "S1",
        "cohort": "catalog",
        "news_id": "100336",
        "official_text": "チャートイン40週目となる当週",
    },
    {
        "title": "ダンスホール",
        "artist": "Mrs. GREEN APPLE",
        "threshold": 1,
        "weeks": 20,
        "date": "2022-10-12",
        "regime": "S2",
        "cohort": "new_release",
        "news_id": "117551",
        "official_text": "チャートイン20週目となる当週",
    },
    {
        "title": "115万キロのフィルム",
        "artist": "Official髭男dism",
        "threshold": 2,
        "weeks": 83,
        "date": "2020-12-16",
        "regime": "S1",
        "cohort": "catalog",
        "news_id": "95277",
        "official_text": "チャートイン83週目で総再生回数2億回超え",
    },
    {
        "title": "イエスタデイ",
        "artist": "Official髭男dism",
        "threshold": 2,
        "weeks": 66,
        "date": "2020-12-16",
        "regime": "S1",
        "cohort": "catalog",
        "news_id": "95277",
        "official_text": "チャートイン66週目となる当週、2億回",
    },
    {
        "title": "夜に駆ける",
        "artist": "YOASOBI",
        "threshold": 1,
        "weeks": 18,
        "date": "2020-07-15",
        "regime": "S1",
        "cohort": "new_release",
        "news_id": "90012",
        "official_text": "チャートイン18週目となる当週",
    },
]


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    charts: list[dict[str, Any]] = []
    from datetime import date as date_cls, timedelta

    newest = CHART_DATES[-1]
    for date in CHART_DATES:
        # The public date selector addresses the Monday *after* a past chart
        # Wednesday and returns that previous Wednesday. The newest chart is a
        # separate "Newest" page without date parameters.
        if date == newest:
            url = CHART_URL
        else:
            year, month, day = map(int, date.split("-"))
            selector = date_cls(year, month, day) + timedelta(days=5)
            url = (
                f"{CHART_URL}&year={selector.year}&month={selector.month:02d}"
                f"&day={selector.day:02d}"
            )
        page = fetch(url, f"hot100_{date}.html")
        chart = parse_chart(page, url)
        if chart["date"] != date:
            raise ValueError(f"date mismatch: wanted {date}, got {chart['date']}")
        charts.append(chart)
        print(f"chart {date}: {len(chart['entries'])} rows")

    latest = charts[-1]
    previous = charts[-2]
    latest_ids = {entry["id"] for entry in latest["entries"]}
    previous_ids = {entry["id"] for entry in previous["entries"]}
    exits = len(previous_ids - latest_ids)
    new_count = sum(1 for entry in latest["entries"] if entry["is_new"])
    previous_top10 = {
        entry["id"] for entry in previous["entries"] if entry["rank"] <= 10
    }
    top10 = [entry for entry in latest["entries"] if entry["rank"] <= 10]
    top10_retention = sum(entry["id"] in previous_top10 for entry in top10)
    top10_exits = len(previous_top10 - {entry["id"] for entry in top10})
    points_count = sum(entry["points"] is not None for entry in latest["entries"])

    # The 8-week window is enough for a meaningful seed trajectory without
    # pretending that it is the full historical product.
    history = build_history(charts)
    for entry in latest["entries"]:
        record = history[entry["id"]]
        entry["sparkline"] = record["ranks"]
        entry["peak"] = record["peak"]
        entry["points_available_weeks"] = record["points_available_weeks"]

    chart_payload = {
        "schema": 1,
        "chart": "hot100",
        "chart_label": "JAPAN HOT 100",
        "date": latest["date"],
        "source": latest["url"],
        "source_root": CHART_URL,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "coverage": {
            "entries": len(latest["entries"]),
            "points_published": points_count,
            "points_ratio": round(points_count / len(latest["entries"]), 3),
            "weeks_in_seed": len(charts),
            "note": "Billboard JAPAN 公开页仅对前 50 名显示综合点数；51–100 名保留名次，不补零、不估算。",
        },
        "summary": {
            "new": new_count,
            "exits": exits,
            "top10_retention": top10_retention,
            "top10_exits": top10_exits,
            "turnover": round(new_count / 100, 3),
        },
        "entries": latest["entries"],
    }
    (DATA / "chart.json").write_text(
        json.dumps(chart_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    special_page = fetch(SPECIAL_URL, "special_5087.html")
    special_date_match = re.search(r"(\d{4})/(\d{2})/(\d{2})", special_page)
    special_date = (
        "-".join(special_date_match.groups()) if special_date_match else "2026-12-15"
    )
    statuses = parse_special(special_page)
    status_by_key = {
        (norm(item["title"]), norm(item["artist"])): item for item in statuses
    }
    status_by_title: dict[str, list[dict[str, Any]]] = {}
    for item in statuses:
        status_by_title.setdefault(norm(item["title"]), []).append(item)

    def find_status(title: str, artist: str) -> dict[str, Any] | None:
        direct = status_by_key.get((norm(title), norm(artist)))
        if direct:
            return direct
        candidates = status_by_title.get(norm(title), [])
        return candidates[0] if len(candidates) == 1 else None

    featured_events: list[dict[str, Any]] = []
    for item in FEATURED:
        status = find_status(item["title"], item.get("status_artist", item["artist"]))
        fid = status["id"] if status else song_id(item["title"], item["artist"])
        featured_events.append(
            {
                "song_id": fid,
                "title": item["title"],
                "artist": item["artist"],
                "threshold": item["threshold"],
                "label": f"{item['threshold']}億",
                "weeks": item["weeks"],
                "date": item["date"],
                "basis": "official_stated",
                "family": "chart_in",
                "regime": item["regime"],
                "cohort": item["cohort"],
                "source": f"https://www.billboard-japan.com/d_news/detail/{item['news_id']}/2",
                "official_text": item["official_text"],
                "confidence": "high",
                "status_highest": status["highest"] if status else item["threshold"],
            }
        )

    status_payload = []
    for item in statuses:
        status_payload.append(
            {
                **item,
                "label": f"{item['highest']}億",
                "featured": any(
                    event["song_id"] == item["id"] for event in featured_events
                ),
                "in_seed_chart": item["id"] in history,
            }
        )
    distribution = Counter(item["highest"] for item in statuses)
    milestones_payload = {
        "schema": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "as_of": special_date,
        "source": SPECIAL_URL,
        "summary": {
            "songs": len(statuses),
            "artists": len({item["artist"] for item in statuses}),
            "max_threshold": max(distribution),
            "distribution": [
                {"threshold": threshold, "label": f"{threshold}億", "count": count}
                for threshold, count in sorted(distribution.items())
            ],
        },
        "regimes": [
            {"id": "S1", "from": "2017-01-02", "to": "2021-06-23", "scope": "top100"},
            {"id": "S2", "from": "2021-06-30", "to": "2025-06-25", "scope": "top300"},
            {"id": "S3", "from": "2025-07-02", "to": None, "scope": "top300_plus_outside"},
        ],
        "featured": featured_events,
        "status": status_payload,
    }
    (DATA / "milestones.json").write_text(
        json.dumps(milestones_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Merge chart songs and featured songs into one detail map. Songs outside
    # the 8-week chart window keep only their official milestone context.
    songs: dict[str, dict[str, Any]] = {}
    for key, record in history.items():
        songs[key] = {
            "id": key,
            "title": record["title"],
            "artist": record["artist"],
            "dates": [chart["date"] for chart in charts],
            "ranks": record["ranks"],
            "points": record["points"],
            "latest_rank": record["latest_rank"],
            "peak": record["peak"],
            "first_date": record["first_date"],
            "last_date": record["last_date"],
            "weeks_on_chart": record["weeks_on_chart"],
            "points_max": record["points_max"],
            "points_available_weeks": record["points_available_weeks"],
            "has_history": record["has_history"],
            "status_highest": None,
            "status_label": None,
            "milestones": [],
            "source": next(
                (chart["url"] for chart in charts if key in {e["id"] for e in chart["entries"]}),
                CHART_URL,
            ),
        }
    for event in featured_events:
        song = songs.setdefault(
            event["song_id"],
            {
                "id": event["song_id"],
                "title": event["title"],
                "artist": event["artist"],
                "dates": [chart["date"] for chart in charts],
                "ranks": [None] * len(charts),
                "points": [None] * len(charts),
                "latest_rank": None,
                "peak": None,
                "first_date": None,
                "last_date": None,
                "weeks_on_chart": None,
                "points_max": None,
                "points_available_weeks": 0,
                "has_history": False,
                "status_highest": None,
                "status_label": None,
                "milestones": [],
                "source": SPECIAL_URL,
            },
        )
        song["milestones"].append(event)
        if event.get("status_highest"):
            song["status_highest"] = event["status_highest"]
            song["status_label"] = f"{event['status_highest']}億"
    for song in songs.values():
        song["milestones"].sort(key=lambda item: (item["threshold"], item["date"]))
        song["badges"] = []
        if song["latest_rank"] and song["latest_rank"] <= 10:
            song["badges"].append("top10")
        if song["latest_rank"] and song["weeks_on_chart"] == 1:
            song["badges"].append("new_entry")
        if song["points_available_weeks"] >= 4:
            song["badges"].append("points_trace")

    songs_payload = {
        "schema": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "songs": songs,
    }
    (DATA / "songs.json").write_text(
        json.dumps(songs_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        f"wrote chart.json, milestones.json, songs.json — "
        f"{len(songs)} songs, {len(statuses)} milestone statuses"
    )


if __name__ == "__main__":
    main()