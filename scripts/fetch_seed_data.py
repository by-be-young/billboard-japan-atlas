#!/usr/bin/env python3
"""Build the static dataset for J-Chart Atlas from public Billboard JAPAN pages.

v0.8 pipeline (no backend, auditable, cache-first):

1. Hot 100 weekly charts
   - Starts at the newest chart (no query params) and walks backwards through
     the official "＜ LastWeek" link until the window start (2019-01-02),
     covering the same 416-week window as the Streaming Songs archive.
   - Every raw HTML page is cached under .cache/billboard/hot100_<date>.html.

2. Streaming milestone events
   - Weekly survey articles ("ストリーミングまとめ") are pulled from the
     site-wide news search JSON endpoint and parsed into events:
     (chart date, threshold, artist, title, release date).
   - Chart date is taken from the "集計期間" line (period end + 3 days =
     Wednesday). Fallbacks: explicit "YYYY年M月D日公開" or publication date.
   - For each event the weeks-to-milestone are resolved in this order:
       a. official_stated  — 13 hand-verified single-song articles (featured)
       b. official_chart   — the song is on that week's Streaming Songs top 100:
                             read the official "チャートイン：N"
       c. computed_chart   — the song is not on that week's chart, but has an
                             official chart-in anchor within the contiguous
                             Streaming Songs window (2019-01-02 → 2026-12-16).
                             chart-in only advances on weeks on chart, so the
                             value at the last charted week before the event is
                             the chart-in at the milestone week. Validated on
                             every official_chart event that has a prior
                             appearance.
       d. unresolved       — no Streaming Songs record before the event, or the
                             chart week itself is not published yet.
   - The same anchor identity verifies official_chart rows against their
     previous appearance; any mismatch aborts the build.

3. Outputs (src/data/*.json, compact):
   - chart.json            latest Hot 100 week, sparkline, weekly pulse (schema 3)
   - hot100_archive.json   every Hot 100 week in the window, official fields
   - streaming.json        every Streaming Songs week in the window (schema 1)
   - songs.json            sparse per-song trajectories + aggregates (schema 2)
   - milestones.json       1,050 status rows, 13 featured events, dated events

Run:
    python scripts/fetch_seed_data.py

Network is only used for cache misses; the generated JSON is committed so
`npm run dev` works offline.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date as date_cls
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "billboard"
DATA = ROOT / "src" / "data"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)

CHART_URL = "https://www.billboard-japan.com/charts/detail?a=hot100"
STREAMING_URL = "https://www.billboard-japan.com/charts/detail?a=stsongs"
NEWS_URL = "https://www.billboard-japan.com/d_news/detail/{news_id}/2"
SEARCH_URL = (
    "https://www.billboard-japan.com/search/dailynews.json"
    "?search_word={word}&page={page}"
)
SPECIAL_URL = "https://www.billboard-japan.com/special/detail/5087"

WINDOW_START = "2019-01-02"  # oldest Hot 100 week kept in the window (inclusive)
WINDOW_END = "2026-12-16"  # newest Hot 100 week pinned for this release (the site is a snapshot)
STREAMING_START = "2019-01-02"  # contiguous Streaming Songs coverage start (archive window)
STREAMING_END = "2026-12-16"  # newest Streaming Songs week
SUMMARY_KEYWORD = "ストリーミングまとめ"


# --------------------------------------------------------------------------
# fetch + text helpers
# --------------------------------------------------------------------------
def fetch(url: str, filename: str, min_size: int = 20_000, pause: float = 0.8) -> str:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / filename
    if path.exists() and path.stat().st_size > min_size:
        return path.read_text(encoding="utf-8", errors="replace")
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/json",
            "Accept-Language": "ja,en;q=0.8",
            "Connection": "close",
        },
    )
    last_error: Exception | None = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                body = response.read().decode("utf-8", errors="replace")
            if len(body) < min_size:
                raise ValueError(f"suspiciously small response ({len(body)} B): {url}")
            path.write_text(body, encoding="utf-8")
            time.sleep(pause)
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


def norm_base(value: str) -> str:
    """Normalised title with a trailing parenthetical (feat./version notes) removed."""
    value = unicodedata.normalize("NFKC", value).lower()
    value = re.sub(r"\s*[\(（][^\)）]*[\)）]\s*$", "", value)
    return re.sub(r"[\s・･\-—–_/]+", "", value)


# Cross-script / stage-name aliases used by official news credits.  Keys and
# values are already stripped of spaces and punctuation by _artist_part_key().
ARTIST_ALIASES = {
    "ジミン": "jimin",
    "jimin": "jimin",
    "ジョングク": "jungkook",
    "jungkook": "jungkook",
    "ロゼ": "rose",
    "rose": "rose",
    "rosé": "rose",
    "ブルーノマーズ": "brunomars",
    "brunomars": "brunomars",
    "ザキッドラロイ": "thekidlaroi",
    "thekidlaroi": "thekidlaroi",
    "ザキッドラロイxジャスティンビーバー": "justinbieber&thekidlaroi",
    "ジャスティンビーバー": "justinbieber",
    "justinbieber": "justinbieber",
    "ビリーアイリッシュ": "billieeilish",
    "billieeilish": "billieeilish",
    "エドシーラン": "edsheeran",
    "edsheeran": "edsheeran",
    "テイラースウィフト": "taylorswift",
    "taylorswift": "taylorswift",
    "アリアナグランデ": "arianagrande",
    "arianagrande": "arianagrande",
    "デュアリパ": "dualipa",
    "dualipa": "dualipa",
    "コールドプレイ": "coldplay",
    "coldplay": "coldplay",
    "マルーン5": "maroon5",
    "maroon5": "maroon5",
}


def _artist_part_key(part: str) -> str:
    value = unicodedata.normalize("NFKC", part).lower()
    value = re.sub(r"[（(][^）)]*[）)]", "", value)
    value = re.sub(r"[\s・･\-—–_/.,'\"!?！？、。]", "", value)
    value = value.replace("＆", "&").replace("×", "&").replace("✕", "&")
    return ARTIST_ALIASES.get(value, value)


def artist_identity(artist: str) -> str:
    """Normalised artist identity with parenthetical aliases removed.

    e.g. "Aimer(エメ)" / "Aimer" compare equal, and collaboration separators
    (& / ×) plus a small table of cross-script credits (JIMIN / ジミン,
    ROSÉ / ロゼ) map to the same canonical parts.  A trailing "feat. ..."
    credit is ignored for identity comparison.
    """
    base = unicodedata.normalize("NFKC", artist or "")
    base = re.sub(
        r"\s*(?:-?\s*)?(?:(?:feat|ft)\.\s*|(?:feat|ft)\s+).*$",
        "",
        base,
        flags=re.I,
    )
    base = re.sub(r"[（(][^）)]*[）)]", "", base)
    parts = re.split(r"&|＆|×|✕", base)
    keys = sorted(_artist_part_key(part) for part in parts if part.strip())
    return "&".join(keys)


def artist_matches(left: str, right: str) -> bool:
    """True when two credits identify the same artist (exact or alias-normalised)."""
    if norm(left) == norm(right):
        return True
    key_left = artist_identity(left)
    return bool(key_left) and key_left == artist_identity(right)


def match_title(value: str) -> str:
    """Loose title key for article credits: small kana / punctuation / width."""
    value = unicodedata.normalize("NFKC", value or "").lower()
    value = value.replace("’", "'").replace("‘", "'")
    small = str.maketrans(
        "ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮ",
        "あいうえおつやゆよわアイウエオツヤユヨワ",
    )
    value = value.translate(small)
    return re.sub(r"[\s・･\-—–_/.,'\"!?！？、。]+", "", value)


def match_base(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value or "")
    normalized = re.sub(r"\s*[\(（][^\)）]*[\)）]?\s*$", "", normalized)
    normalized = re.sub(
        r"\s*(?:-?\s*)?(?:(?:feat|ft)\.\s*|(?:feat|ft)\s+).*$",
        "",
        normalized,
        flags=re.I,
    )
    return match_title(normalized)


# Article headlines use Japanese translated titles for some Western songs, while
# the official special / streaming tables use the English title.  Keyed by
# (match_title(article title), artist_identity(artist)).
ARTICLE_TITLE_ALIASES = {
    (match_title("バッド・ガイ"), "billieeilish"): "bad guy",
    (match_title("ステイ"), "justinbieber&thekidlaroi"): "Stay",
    (match_title("シェイプ・オブ・ユー"), "edsheeran"): "Shape of You",
    (
        match_title("丸ノ内サディスティック"),
        "椎名林檎",
    ): "丸の内サディスティック",
}


def song_id(title: str, artist: str) -> str:
    digest = hashlib.sha1(f"{norm(title)}::{norm(artist)}".encode()).hexdigest()
    return f"s_{digest[:10]}"


def regime_for(date: str) -> str:
    if date <= "2021-06-23":
        return "S1"
    if date <= "2025-06-25":
        return "S2"
    return "S3"


def write_json(name: str, payload: Any) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"
    (DATA / name).write_text(text, encoding="utf-8")
    print(f"  wrote {name}: {len(text.encode('utf-8')):,} B")


# --------------------------------------------------------------------------
# Hot 100
# --------------------------------------------------------------------------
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
        weeks: int | None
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


def last_week_url(page: str) -> str | None:
    match = re.search(r'<a href="([^"]+)"[^>]*>\s*＜&nbsp;LastWeek', page)
    if not match:
        match = re.search(
            r'href="([^"]*charts/detail\?a=hot100[^"]*year=[^"]*)"[^>]*>.*?LastWeek',
            page,
            flags=re.S,
        )
    if not match:
        return None
    return "https://www.billboard-japan.com" + html.unescape(match.group(1))


def load_hot100_window() -> list[dict[str, Any]]:
    """Walk Hot 100 weeks backwards through the official LastWeek links."""
    newest_cache = CACHE / "hot100_latest.html"
    if newest_cache.exists():
        newest_cache.unlink()  # always refresh the newest page
    newest_raw = fetch(CHART_URL, "hot100_latest.html")
    chart = parse_chart(newest_raw, CHART_URL)
    canonical = CACHE / f"hot100_{chart['date']}.html"
    canonical.write_text(newest_raw, encoding="utf-8")

    charts = [chart]
    page = newest_raw
    while chart["date"] > WINDOW_START:
        url = last_week_url(page)
        if not url:
            print("  ! stopped: LastWeek link not found")
            break
        selector = re.search(r"year=(\d+)&month=(\d+)&day=(\d+)", url)
        if not selector:
            print("  ! stopped: unparsable LastWeek link", url)
            break
        sel = date_cls(*(int(group) for group in selector.groups()))
        expected = (sel - timedelta(days=5)).isoformat()
        page = fetch(url, f"hot100_{expected}.html")
        chart = parse_chart(page, url)
        if chart["date"] != expected:
            print(f"  note: {expected} selector returned {chart['date']}")
            (CACHE / f"hot100_{chart['date']}.html").write_text(page, encoding="utf-8")
        charts.append(chart)
        if len(charts) > 500:
            raise RuntimeError("LastWeek walk did not terminate")

    by_date: dict[str, dict[str, Any]] = {}
    for item in charts:
        if item["date"] in by_date:
            continue  # newest URL may equal the canonical cached copy
        by_date[item["date"]] = item
    ordered = [by_date[date] for date in sorted(by_date)]

    gaps = []
    for a, b in zip(ordered, ordered[1:]):
        delta = (date_cls.fromisoformat(b["date"]) - date_cls.fromisoformat(a["date"])).days
        if delta != 7:
            gaps.append((a["date"], b["date"], delta))
    print(
        f"  Hot 100 window: {len(ordered)} weeks "
        f"{ordered[0]['date']} → {ordered[-1]['date']}"
        + (f"  (gaps: {gaps})" if gaps else "  (no gaps)")
    )
    if gaps:
        raise RuntimeError(f"Hot 100 window has non-weekly gaps: {gaps}")
    return ordered


# --------------------------------------------------------------------------
# Weekly streaming surveys → events
# --------------------------------------------------------------------------
PERIOD_RE = re.compile(
    r"集計期間[：:]\s*(\d{4})年(\d{1,2})月(\d{1,2})日\s*[～〜~]\s*"
    r"(?:(\d{4})年)?(?:(\d{1,2})月)?(\d{1,2})日"
)
EXPLICIT_RE = re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日公開")
THRESHOLD_RE = re.compile(r"^■\s*([0-9０-９]+)\s*億回")
DATE_LINE_RE = re.compile(r"^(\d{4})/(\d{1,2})/(\d{1,2})")
SONG_LINE_RE = re.compile(r"^(.+?)「(.+)」$")


def resolve_chart_date(published: str, text: str) -> tuple[str, str]:
    """The chart Wednesday a weekly survey refers to.

    A survey's own "集計期間" always ends on Sunday; the chart is published the
    Wednesday after (period end + 3 days). Example: 2025-05-12〜05-18 → 2025-05-21.
    """
    period = PERIOD_RE.search(text)
    if period:
        y1, m1, d1, y2, m2, d2 = period.groups()
        end = date_cls(int(y2 or y1), int(m2 or m1), int(d2))
        return (end + timedelta(days=3)).isoformat(), "period_end"
    explicit = EXPLICIT_RE.search(text)
    if explicit:
        y, m, d = (int(value) for value in explicit.groups())
        return date_cls(y, m, d).isoformat(), "body_explicit"
    pub = datetime.strptime(published[:10], "%Y/%m/%d").date()
    delta = (2 - pub.weekday()) % 7  # next/this Wednesday
    return (pub + timedelta(days=delta)).isoformat(), "derived_publication"


def load_summary_articles() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    page = 1
    page_count = 1
    while page <= page_count and page <= 80:
        url = SEARCH_URL.format(
            word=urllib.parse.quote(SUMMARY_KEYWORD), page=page
        )
        raw = fetch(url, f"search_summary_p{page}.json", min_size=200)
        payload = json.loads(raw)
        if not isinstance(payload, list) or not payload:
            break
        block = payload[0]
        page_count = int(block.get("page_count") or 1)
        batch = block.get("data") or []
        if not batch:
            break
        items.extend(batch)
        page += 1
    unique: dict[str, dict[str, Any]] = {}
    for item in items:
        unique.setdefault(item["id"], item)
    ordered = sorted(unique.values(), key=lambda entry: entry["date"])
    (CACHE / "summary_articles.json").write_text(
        json.dumps(ordered, ensure_ascii=False), encoding="utf-8"
    )
    print(f"  weekly survey articles: {len(ordered)}")
    return ordered


def plain_lines(fragment: str) -> list[str]:
    text = re.sub(r"<br\s*/?>", "\n", fragment)
    text = re.sub(r"</p>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).replace("\u3000", " ")
    return [line.strip() for line in text.splitlines() if line.strip()]


def parse_summary_events(articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Parse every survey body into (threshold, artist, title, release) rows."""
    events: list[dict[str, Any]] = []
    mismatched_articles: list[tuple[str, int | None, int]] = []
    for article in articles:
        lines = plain_lines(article["body"])
        text = "\n".join(lines)
        chart_date, date_source = resolve_chart_date(article["date"], text)
        announced = re.search(r"新たに(\d+)曲", text)
        announced_n = int(announced.group(1)) if announced else None

        threshold: int | None = None
        parsed: list[tuple[int, str, str, str | None]] = []
        pending: tuple[str, str] | None = None

        def flush(release: str | None) -> None:
            nonlocal pending
            if pending is not None:
                assert threshold is not None
                parsed.append((threshold, pending[0], pending[1], release))
                pending = None

        for line in lines:
            heading = THRESHOLD_RE.match(line)
            if heading:
                flush(None)
                threshold = int(heading.group(1))
                continue
            if threshold is None:
                continue
            if line.startswith(("★", "※", "http", "（", "(")):
                continue
            date_match = DATE_LINE_RE.match(line)
            if date_match and pending is not None:
                y, mo, d = (int(value) for value in date_match.groups())
                flush(f"{y:04d}-{mo:02d}-{d:02d}")
                continue
            song_match = SONG_LINE_RE.match(line)
            if song_match and "リリース" not in line:
                flush(None)
                pending = (song_match.group(1).strip(), song_match.group(2).strip())
        flush(None)

        if announced_n is not None and announced_n != len(parsed):
            mismatched_articles.append((article["id"], announced_n, len(parsed)))
        for th, artist, title, release in parsed:
            events.append(
                {
                    "news_id": article["id"],
                    "published": article["date"],
                    "chart_date": chart_date,
                    "date_basis": date_source,
                    "threshold": th,
                    "artist": artist,
                    "title": title,
                    "release_date": release,
                }
            )
    print(
        f"  parsed events: {len(events)} from {len(articles)} articles; "
        f"article count mismatches: {len(mismatched_articles)} {mismatched_articles[:4]}"
    )
    return events


# --------------------------------------------------------------------------
# Streaming Songs weekly charts (archive window: STREAMING_START → STREAMING_END)
# --------------------------------------------------------------------------
def parse_streaming_chart(page: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for rank_text, block in re.findall(
        r'<tr class="rank(\d+)"[^>]*>(.*?)</tr>', page, flags=re.S
    ):
        rank = int(rank_text)
        if rank > 100:
            continue
        title_match = re.search(
            r'<p class="musuc_title">\s*(.*?)\s*</p>', block, flags=re.S
        )
        artist_match = re.search(
            r'<p class="artist_name">(.*?)</p>', block, flags=re.S
        )
        weeks_match = re.search(r"チャートイン：(\d+)", block)
        prev_match = re.search(r"前回：(\d+)", block)
        rows.append(
            {
                "rank": rank,
                "title": plain(title_match.group(1)) if title_match else "",
                "artist": plain(artist_match.group(1)) if artist_match else "",
                "weeks": int(weeks_match.group(1)) if weeks_match else None,
                "previous_rank": int(prev_match.group(1)) if prev_match else None,
                "is_new": 'class="new"' in block,
            }
        )
    rows.sort(key=lambda item: item["rank"])
    return rows


def streaming_page_url(date: str) -> str:
    """Historical Streaming Songs page URL (selector = chart Wednesday + 5 days)."""
    selector = date_cls.fromisoformat(date) + timedelta(days=5)
    return (
        f"{STREAMING_URL}&year={selector.year}"
        f"&month={selector.month:02d}&day={selector.day:02d}"
    )


def fetch_streaming_window() -> None:
    """Fetch every missing Streaming Songs week page into the cache."""
    CACHE.mkdir(parents=True, exist_ok=True)
    cursor = date_cls.fromisoformat(STREAMING_START)
    last = date_cls.fromisoformat(STREAMING_END)
    fetched = 0
    while cursor <= last:
        date = cursor.isoformat()
        path = CACHE / f"stsongs_{date}.html"
        if not (path.exists() and path.stat().st_size > 20_000):
            url = streaming_page_url(date)
            page = fetch(url, f"stsongs_{date}.html", pause=0.6)
            page_date = re.search(r"(\d{4})/(\d{2})/(\d{2}) 公開", page)
            if page_date and "-".join(page_date.groups()) != date:
                raise RuntimeError(
                    f"Streaming selector {url} returned chart date "
                    f"{'-'.join(page_date.groups())}, expected {date}"
                )
            fetched += 1
            if fetched % 20 == 0:
                print(f"  Streaming Songs: fetched {fetched} new weeks (through {date})")
        cursor += timedelta(days=7)
    print(f"  Streaming Songs cache: {fetched} new week pages fetched")


def load_streaming_charts() -> dict[str, list[dict[str, Any]]]:
    charts: dict[str, list[dict[str, Any]]] = {}
    for path in sorted(CACHE.glob("stsongs_*.html")):
        match = re.match(r"stsongs_(\d{4}-\d{2}-\d{2})\.html$", path.name)
        if not match:
            continue
        date = match.group(1)
        if not (STREAMING_START <= date <= STREAMING_END):
            continue
        page = path.read_text(encoding="utf-8", errors="replace")
        page_date = re.search(r"(\d{4})/(\d{2})/(\d{2}) 公開", page)
        if page_date:
            page_date_text = "-".join(page_date.groups())
            if page_date_text != date:
                print(f"  note: {path.name} reports chart date {page_date_text}")
                date = page_date_text
        charts[date] = parse_streaming_chart(page)

    expected: list[str] = []
    cursor = date_cls.fromisoformat(STREAMING_START)
    last = date_cls.fromisoformat(STREAMING_END)
    while cursor <= last:
        expected.append(cursor.isoformat())
        cursor += timedelta(days=7)
    missing = [day for day in expected if day not in charts]
    print(
        f"  Streaming Songs charts: {len(charts)} weeks in window, "
        f"{len(missing)} missing {missing[:5]}"
    )
    if missing:
        raise RuntimeError(f"Streaming Songs window is not contiguous: {missing[:10]}")
    return charts


def build_streaming_payload(
    charts: dict[str, list[dict[str, Any]]], generated_at: str
) -> dict[str, Any]:
    """Compact Streaming Songs archive + per-song window facts.

    Every value comes from the official weekly page: rank, previous rank
    (前回：- → null, flagged new), and cumulative chart-in weeks.
    Row = [songIndex, rank, previous_rank|null, is_new(0/1), weeks_on_chart|null].
    """
    dates = sorted(charts)
    song_ids: list[str] = []
    song_index: dict[str, int] = {}
    song_meta: dict[str, dict[str, str]] = {}
    stats: dict[str, dict[str, Any]] = {}
    weeks_out: list[list[list[int | None]]] = []
    weekly: list[dict[str, Any]] = []
    entries_by_week: list[list[dict[str, Any]]] = []

    prev_ids: set[str] | None = None
    prev_top10: set[str] | None = None

    for week_idx, date in enumerate(dates):
        rows = sorted(charts[date], key=lambda item: item["rank"])
        if len(rows) != 100:
            raise ValueError(f"Streaming Songs week {date} has {len(rows)} rows")
        week_rows: list[list[int | None]] = []
        week_entries: list[dict[str, Any]] = []
        seen_this_week: set[str] = set()

        for row in rows:
            sid = song_id(row["title"], row["artist"])
            idx = song_index.get(sid)
            if idx is None:
                idx = len(song_ids)
                song_index[sid] = idx
                song_ids.append(sid)
            song_meta.setdefault(
                sid, {"title": row["title"], "artist": row["artist"]}
            )
            week_rows.append(
                [
                    idx,
                    row["rank"],
                    row["previous_rank"],
                    1 if row["is_new"] else 0,
                    row["weeks"],
                ]
            )
            week_entries.append(
                {
                    "rank": row["rank"],
                    "id": sid,
                    "title": row["title"],
                    "artist": row["artist"],
                    "previous_rank": row["previous_rank"],
                    "is_new": bool(row["is_new"]),
                    "weeks_on_chart": row["weeks"],
                }
            )
            if sid in seen_this_week:
                continue
            seen_this_week.add(sid)
            st = stats.get(sid)
            if st is None:
                st = {
                    "peak": row["rank"],
                    "peak_date": date,
                    "first_date": date,
                    "last_date": date,
                    "latest_rank": row["rank"],
                    "weeks_in_window": 0,
                    "top3_weeks": 0,
                    "top10_weeks": 0,
                    "longest_run": 0,
                    "current_run": 0,
                    "reentries": 0,
                    "weeks_on_chart": row["weeks"],
                    "last_week_idx": -1,
                }
                stats[sid] = st
            st["weeks_in_window"] += 1
            if row["rank"] < st["peak"]:
                st["peak"] = row["rank"]
                st["peak_date"] = date
            st["last_date"] = date
            st["latest_rank"] = row["rank"]
            st["weeks_on_chart"] = row["weeks"]
            if row["rank"] <= 3:
                st["top3_weeks"] += 1
            if row["rank"] <= 10:
                st["top10_weeks"] += 1
            if st["last_week_idx"] == week_idx - 1:
                st["current_run"] += 1
            else:
                if st["last_week_idx"] >= 0:
                    st["reentries"] += 1
                st["current_run"] = 1
            st["last_week_idx"] = week_idx
            if st["current_run"] > st["longest_run"]:
                st["longest_run"] = st["current_run"]

        ids_set = {entry["id"] for entry in week_entries}
        top10 = {entry["id"] for entry in week_entries if entry["rank"] <= 10}
        new_count = sum(1 for entry in week_entries if entry["is_new"])
        if prev_ids is not None and prev_top10 is not None:
            weekly.append(
                {
                    "date": date,
                    "new": new_count,
                    "exits": len(prev_ids - ids_set),
                    "top10_retention": len(prev_top10 & top10),
                    "turnover": round(new_count / 100, 3),
                }
            )
        prev_ids = ids_set
        prev_top10 = top10
        weeks_out.append(week_rows)
        entries_by_week.append(week_entries)

    latest = weekly[-1] if weekly else {"new": 0, "exits": 0, "top10_retention": 0, "turnover": 0}
    songs_out: dict[str, dict[str, Any]] = {}
    for sid, st in stats.items():
        meta = song_meta.get(sid, {"title": "", "artist": ""})
        songs_out[sid] = {
            "title": meta["title"],
            "artist": meta["artist"],
            "peak": st["peak"],
            "peak_date": st["peak_date"],
            "first_date": st["first_date"],
            "last_date": st["last_date"],
            "latest_rank": st["latest_rank"],
            "weeks_in_window": st["weeks_in_window"],
            "top3_weeks": st["top3_weeks"],
            "top10_weeks": st["top10_weeks"],
            "longest_run": st["longest_run"],
            "reentries": st["reentries"],
            "weeks_on_chart": st["weeks_on_chart"],
        }

    latest_entries: list[dict[str, Any]] = []
    for entry in entries_by_week[-1]:
        st = stats[entry["id"]]
        latest_entries.append(
            {
                **entry,
                "delta": (
                    entry["previous_rank"] - entry["rank"]
                    if entry["previous_rank"] is not None
                    else None
                ),
                "peak": st["peak"],
                "weeks_in_window": st["weeks_in_window"],
                "top10_weeks": st["top10_weeks"],
            }
        )

    return {
        "schema": 1,
        "chart": "streaming_songs",
        "chart_label": "BILLBOARD JAPAN TOP STREAMING SONGS",
        "date": dates[-1],
        "source": STREAMING_URL,
        "source_root": STREAMING_URL,
        "fetched_at": generated_at,
        "coverage": {
            "entries": 100,
            "weeks_in_window": len(dates),
            "window_from": dates[0],
            "window_to": dates[-1],
            "songs": len(song_ids),
        },
        "summary": {
            "new": latest["new"],
            "exits": latest["exits"],
            "top10_retention": latest["top10_retention"],
            "top10_exits": 10 - latest["top10_retention"],
            "turnover": latest["turnover"],
        },
        "weekly": weekly,
        "songs": songs_out,
        "archive": {"dates": dates, "song_ids": song_ids, "weeks": weeks_out},
        "entries": latest_entries,
    }


def build_streaming_index(charts: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    songs: dict[tuple[str, str], dict[str, Any]] = {}
    by_title: dict[str, set[tuple[str, str]]] = {}
    by_base: dict[str, set[tuple[str, str]]] = {}
    for date in sorted(charts):
        for row in charts[date]:
            key = (norm(row["title"]), norm(row["artist"]))
            record = songs.setdefault(
                key, {"title": row["title"], "artist": row["artist"], "seen": []}
            )
            record["seen"].append((date, row["weeks"]))
            by_title.setdefault(norm(row["title"]), set()).add(key)
            by_base.setdefault(norm_base(row["title"]), set()).add(key)
    return {"songs": songs, "by_title": by_title, "by_base": by_base}


def find_streaming_key(
    title: str, artist: str, index: dict[str, Any]
) -> tuple[str, str] | None:
    """Find a unique streaming-chart identity for (title, artist).

    Title-only uniqueness is never enough: a same-title song by another artist
    must stay unresolved instead of borrowing the wrong chart-in weeks.
    """
    songs = index["songs"]
    nt, na = norm(title), norm(artist)
    if (nt, na) in songs:
        return (nt, na)

    def unique_artist_match(candidates: set[tuple[str, str]]) -> tuple[str, str] | None:
        matched = [key for key in candidates if artist_matches(artist, songs[key]["artist"])]
        return matched[0] if len(matched) == 1 else None

    hit = unique_artist_match(index["by_title"].get(nt, set()))
    if hit is not None:
        return hit
    hit = unique_artist_match(index["by_base"].get(norm_base(title), set()))
    if hit is not None:
        return hit

    # Loose spelling variants (small kana, curly apostrophes, punctuation,
    # feat. parentheses).  Artist identity is still checked for every candidate
    # and ambiguity stays unresolved.
    songs = index["songs"]
    loose_title = match_title(title)
    loose = [
        key
        for key, record in songs.items()
        if match_title(record["title"]) == loose_title
        and artist_matches(artist, record["artist"])
    ]
    if len(loose) == 1:
        return loose[0]
    loose_base_title = match_base(title)
    loose_base = [
        key
        for key, record in songs.items()
        if match_base(record["title"]) == loose_base_title
        and artist_matches(artist, record["artist"])
    ]
    if len(loose_base) == 1:
        return loose_base[0]
    return None


def resolve_summary_events(
    events: list[dict[str, Any]],
    charts: dict[str, list[dict[str, Any]]],
    index: dict[str, Any],
) -> list[dict[str, Any]]:
    """Attach weeks + basis to every survey event and verify the anchor identity."""
    anchor_ok = 0
    anchor_bad: list[str] = []
    stats: Counter[str] = Counter()
    resolved: list[dict[str, Any]] = []

    for event in events:
        chart_date = event["chart_date"]
        if chart_date not in charts:
            stats["pending_chart_page"] += 1
            resolved.append(
                {
                    **event,
                    "weeks": None,
                    "basis": None,
                    "anchor": None,
                    "unresolved_reason": "chart_page_not_published",
                }
            )
            continue
        rows = charts[chart_date]
        nt, na = norm(event["title"]), norm(event["artist"])
        hit = None
        for row in rows:
            if norm(row["title"]) == nt and norm(row["artist"]) == na:
                hit = row
                break
        if hit is None:
            candidates = [
                row
                for row in rows
                if norm_base(row["title"]) == norm_base(event["title"])
                and norm(row["artist"]) == na
            ]
            if len(candidates) == 1:
                hit = candidates[0]

        if hit is not None:
            key = (norm(hit["title"]), norm(hit["artist"]))
            seen = index["songs"][key]["seen"]
            position = next(i for i, (day, _) in enumerate(seen) if day == chart_date)
            if position > 0:
                # Anchor identity: chart-in advances by exactly 1 per charted
                # week, and `seen` lists charted weeks only — so the previous
                # charted appearance must carry (weeks - 1).
                prev_weeks = seen[position - 1][1]
                predicted = prev_weeks + 1
                if predicted == hit["weeks"]:
                    anchor_ok += 1
                else:
                    anchor_bad.append(
                        f"{hit['title']} / {hit['artist']} @ {chart_date}: "
                        f"official {hit['weeks']} vs predicted {predicted}"
                    )
            stats["official_chart"] += 1
            resolved.append(
                {
                    **event,
                    "weeks": hit["weeks"],
                    "basis": "official_chart",
                    "anchor": None,
                    "unresolved_reason": None,
                    "stream_title": hit["title"],
                    "stream_artist": hit["artist"],
                }
            )
            continue

        key = find_streaming_key(event["title"], event["artist"], index)
        if key is None:
            stats["unresolved_no_stream_record"] += 1
            resolved.append(
                {
                    **event,
                    "weeks": None,
                    "basis": None,
                    "anchor": None,
                    "unresolved_reason": "never_on_streaming_chart_in_window",
                }
            )
            continue
        seen = index["songs"][key]["seen"]
        prior = [(day, weeks) for day, weeks in seen if day <= chart_date]
        if not prior:
            stats["unresolved_appears_later"] += 1
            resolved.append(
                {
                    **event,
                    "weeks": None,
                    "basis": None,
                    "anchor": None,
                    "unresolved_reason": "first_stream_appearance_after_event",
                }
            )
            continue
        anchor_date, anchor_weeks = prior[-1]
        stats["computed_chart"] += 1
        resolved.append(
            {
                **event,
                "weeks": anchor_weeks,
                "basis": "computed_chart",
                "anchor": {"date": anchor_date, "weeks": anchor_weeks},
                "unresolved_reason": None,
                "stream_title": index["songs"][key]["title"],
                "stream_artist": index["songs"][key]["artist"],
            }
        )

    print(f"  resolution: {dict(stats)}")
    print(f"  anchor identity check: {anchor_ok} ok / {len(anchor_bad)} mismatched")
    if anchor_bad:
        for line in anchor_bad[:10]:
            print("   !", line)
        raise RuntimeError("chart-in anchor identity failed; refusing to emit data")
    return resolved


# --------------------------------------------------------------------------
# Individual streaming milestone articles (dailynews search corpus)
# --------------------------------------------------------------------------
MILESTONE_SEARCH_KEYS = {
    "cum": "ストリーミング累計 億回",
    "toppa": "億回再生突破",
    "wo": "億回再生を突破",
    "over": "億回突破 ストリーミング",
    "kaisai": "億回再生 突破 ストリーミング",
    **{f"t{n}": f"ストリーミング {n}億回" for n in range(1, 14)},
}
MILESTONE_EXCLUDE = (
    "年間", "上半期", "月間", "今週のストリーミングまとめ",
    "MV", "ミュージック・ビデオ", "YouTube", "TikTok",
)
MILESTONE_TITLE_RE = re.compile(r"^(.+?)「(.+?)」")
WEEK_TOKEN_RE = re.compile(r"(?P<weeks>\d{1,3})\s*週目")
PAIR_TOKEN_RE = re.compile(
    r"(?P<weeks>\d{1,3})\s*週目"
    r"|(?P<th>\d{1,2})\s*億回"
    r"|(?P<y>\d{4})年(?P<m>\d{1,2})月(?P<d>\d{1,2})日(?P<kind>付|公開)"
)
QUOTE_RE = re.compile(r"「([^「」]+)」")


def load_milestone_news() -> list[dict[str, Any]]:
    """Pull cached dailynews search pages for all milestone keyword families."""
    CACHE.mkdir(parents=True, exist_ok=True)
    items: dict[str, dict[str, Any]] = {}
    for key, keyword in MILESTONE_SEARCH_KEYS.items():
        word = urllib.parse.quote(keyword)
        first_raw = fetch(
            SEARCH_URL.format(word=word, page=1),
            f"msearch_{key}_p1.json",
            min_size=10,
            pause=0.2,
        )
        try:
            first = json.loads(first_raw)
        except Exception:
            continue
        if not isinstance(first, list) or not first:
            continue
        page_count = min(int(first[0].get("page_count") or 1), 200)
        blocks = [first]
        for page in range(2, page_count + 1):
            raw = fetch(
                SEARCH_URL.format(word=word, page=page),
                f"msearch_{key}_p{page}.json",
                min_size=10,
                pause=0.2,
            )
            try:
                payload = json.loads(raw)
            except Exception:
                continue
            if isinstance(payload, list) and payload:
                blocks.append(payload)
        for block in blocks:
            for item in block[0].get("data") or []:
                items.setdefault(item["id"], item)
    ordered = sorted(items.values(), key=lambda entry: entry["date"])
    print(f"  milestone news search items: {len(ordered)} (raw unique)")
    return ordered


def chart_date_from_label(y: int, m: int, d: int, kind: str) -> str | None:
    """Convert a body date label into the displayed chart Wednesday key.

    "YYYY年M月D日付" is the chart issue label (Monday) → displayed Wednesday
    is issue - 5 days.  "YYYY年M月D日公開" is the publication Wednesday.
    """
    try:
        value = date_cls(y, m, d)
    except ValueError:
        return None
    if kind == "付":
        if value.weekday() == 0:
            return (value - timedelta(days=5)).isoformat()
        if value.weekday() == 2:
            return value.isoformat()
        return None
    if value.weekday() == 2:
        return value.isoformat()
    if value.weekday() == 0:
        return (value - timedelta(days=5)).isoformat()
    return None


WORK_QUOTE_BEFORE_RE = re.compile(
    r"(?:アニメ|映画|ドラマ|TV|テレビ|番組|ラジオ|CM|作品|チャンネル|シリーズ|"
    r"舞台|ゲーム|アプリ|コミック|漫画|小説|イベント|コーナー|プロジェクト|"
    r"キャンペーン|主題歌|タイアップ|CMソング)\s*$"
)
WORK_QUOTE_AFTER_RE = re.compile(
    r"^\s*の(?:主題歌|オープニング|エンディング|挿入歌|タイアップ|CM|イメージ|"
    r"オープニングテーマ|エンディングテーマ)"
)


def _is_work_quote(sent: str, match: re.Match[str]) -> bool:
    """True for work titles (anime / drama / film) quoted alongside songs."""
    before = sent[max(0, match.start() - 16):match.start()]
    if WORK_QUOTE_BEFORE_RE.search(before):
        return True
    return bool(WORK_QUOTE_AFTER_RE.match(sent[match.end():match.end() + 20]))


def extract_week_pairs(
    text: str, main_title: str, threshold: int
) -> list[dict[str, Any]]:
    """Extract (weeks, threshold) pairs plus attached explicit chart dates.

    Lines are treated as paragraphs.  Quoted other-song titles are marked;
    an other-song subject before the main title's week clause drops the whole
    sentence (and carries the topic to following "同曲は…" sentences in the
    same paragraph).  Comparison clauses after a main-song week are removed
    individually.
    """
    pairs: list[dict[str, Any]] = []
    main_base = match_base(main_title)
    for raw_line in text.split("\n"):
        line = raw_line.strip()
        if not line:
            continue
        other_topic = False
        for raw_sent in re.split(r"(?<=。)|(?<=！)|(?<=？)", line):
            sent = raw_sent.strip()
            if not sent:
                continue
            matches = list(QUOTE_RE.finditer(sent))
            main_quote = False
            other_spans: list[tuple[int, int]] = []
            for match in matches:
                if match_base(match.group(1)) == main_base:
                    main_quote = True
                elif not _is_work_quote(sent, match):
                    other_spans.append((match.start(), match.end()))
            if "週目" not in sent:
                if main_quote:
                    other_topic = False
                elif other_spans:
                    other_topic = True
                continue
            if not main_quote and not other_spans:
                if other_topic:
                    continue
                marked = sent
            else:
                if other_spans:
                    parts: list[str] = []
                    last = 0
                    for start, end in other_spans:
                        parts.append(sent[last:start])
                        parts.append("《他曲》")
                        last = end
                    parts.append(sent[last:])
                    marked = "".join(parts)
                else:
                    marked = sent
                if main_quote:
                    other_topic = False
            clauses = re.split(r"(?<=、)", marked)
            kept_clauses: list[str] = []
            drop_sentence = False
            for clause in clauses:
                if "《他曲》" in clause:
                    if not kept_clauses or not (
                        WEEK_TOKEN_RE.search("".join(kept_clauses))
                    ):
                        drop_sentence = True
                        break
                    continue
                kept_clauses.append(clause)
            if drop_sentence:
                if not main_quote:
                    other_topic = True
                continue
            cleaned = "".join(kept_clauses)
            if "週目" not in cleaned:
                continue
            tokens: list[tuple[str, Any, int, int]] = []
            for match in PAIR_TOKEN_RE.finditer(cleaned):
                if match.group("weeks") is not None:
                    tokens.append(("w", int(match.group("weeks")), match.start(), match.end()))
                elif match.group("th") is not None:
                    tokens.append(("t", int(match.group("th")), match.start(), match.end()))
                else:
                    iso = chart_date_from_label(
                        int(match.group("y")),
                        int(match.group("m")),
                        int(match.group("d")),
                        match.group("kind"),
                    )
                    if iso:
                        tokens.append(("d", iso, match.start(), match.end()))
            date_tokens = [token for token in tokens if token[0] == "d"]
            pending_w: tuple[int, int, int] | None = None
            pending_t: tuple[int, int, int] | None = None

            def emit(weeks: int, th: int, start: int, end: int) -> None:
                if th < 1 or th > threshold or weeks < 1 or weeks > 500:
                    return
                attached = None
                best_distance = 10**9
                for _, iso, d_start, d_end in date_tokens:
                    if d_start >= start:
                        gap = d_start - end
                        if gap > 24:
                            continue
                    else:
                        gap = start - d_end
                        # Only a tightly attached date before the week token
                        # ("2021年…付チャートで85週目") belongs to the pair;
                        # earlier dates in a long sentence describe chart entry.
                        if gap > 14:
                            continue
                    if gap < best_distance:
                        best_distance = gap
                        attached = iso
                context = cleaned[max(0, start - 12):end + 24].strip()
                pairs.append(
                    {
                        "weeks": weeks,
                        "threshold": th,
                        "date": attached,
                        "context": context,
                    }
                )

            for kind, value, start, end in tokens:
                if kind == "d":
                    continue
                if kind == "w":
                    if pending_t is not None and start - pending_t[2] <= 45:
                        emit(value, pending_t[0], pending_t[1], end)
                        pending_t = None
                        pending_w = None
                    else:
                        pending_t = None
                        pending_w = (value, start, end)
                else:
                    if pending_w is not None and start - pending_w[2] <= 45:
                        emit(pending_w[0], value, pending_w[1], end)
                        pending_w = None
                        pending_t = None
                    else:
                        pending_w = None
                        pending_t = (value, start, end)
    return pairs


def parse_milestone_article(item: dict[str, Any]) -> dict[str, Any] | None:
    name = item["name"].replace("\n", " ").strip()
    if "億回" not in name or "ストリーミング" not in name:
        return None
    if any(word in name for word in MILESTONE_EXCLUDE):
        return None
    match = MILESTONE_TITLE_RE.search(name)
    if not match:
        return None
    artist = re.sub(r"^【[^】]*】", "", match.group(1)).strip()
    title = match.group(2).strip()
    tail = name[match.end():]
    th_match = re.search(r"(\d+)\s*億回", tail)
    if not th_match:
        return None
    threshold = int(th_match.group(1))
    text = "\n".join(plain_lines(item.get("body", "")))
    if "ストリーミング" not in text[:400] or "累計" not in text[:600]:
        return None
    pairs = extract_week_pairs(text, title, threshold)
    try:
        published = datetime.strptime(item["date"][:16], "%Y/%m/%d %H:%M")
    except ValueError:
        return None
    return {
        "news_id": str(item["id"]),
        "published": item["date"],
        "published_at": published,
        "artist": artist,
        "title": title,
        "threshold": threshold,
        "pairs": pairs,
        "text": text,
    }


def _seen_week_date(seen: list[tuple[str, int | None]], weeks: int) -> str | None:
    for day, value in seen:
        if value == weeks:
            return day
    return None


def _seen_weeks_near(
    seen: list[tuple[str, int | None]], weeks: int, pub_date: date_cls, window: int = 12
) -> str | None:
    hits: list[tuple[int, str]] = []
    for day, value in seen:
        if value != weeks:
            continue
        offset = (date_cls.fromisoformat(day) - pub_date).days
        if -45 <= offset <= window:
            hits.append((abs(offset), day))
    hits.sort()
    return hits[0][1] if hits else None


def _seen_weeks_at(seen: list[tuple[str, int | None]], day: str) -> int | None:
    for seen_day, value in seen:
        if seen_day == day:
            return value
    return None


def resolve_milestone_article(
    parsed: dict[str, Any], charts: dict[str, list[dict[str, Any]]], index: dict[str, Any]
) -> dict[str, Any]:
    """Resolve one milestone article into a headline event and ladder events."""
    title = parsed["title"]
    artist = parsed["artist"]
    threshold = parsed["threshold"]
    pub_date = parsed["published_at"].date()
    early_hit: str | None = None
    for date_match in re.finditer(
        r"(\d{4})年(\d{1,2})月(\d{1,2})日(付|公開)", parsed["text"][:600]
    ):
        iso = chart_date_from_label(
            int(date_match.group(1)),
            int(date_match.group(2)),
            int(date_match.group(3)),
            date_match.group(4),
        )
        if not iso:
            continue
        offset = (date_cls.fromisoformat(iso) - pub_date).days
        if -45 <= offset <= 7:
            early_hit = iso
            break
    delta = (pub_date.weekday() - 2) % 7
    derived_pub = (pub_date - timedelta(days=delta)).isoformat()
    stream_key = find_streaming_key(title, artist, index)
    seen = index["songs"][stream_key]["seen"] if stream_key else []
    stream_title = index["songs"][stream_key]["title"] if stream_key else None
    stream_artist = index["songs"][stream_key]["artist"] if stream_key else None

    # ---- headline pair (threshold == headline threshold) ----------------
    head_pairs = [pair for pair in parsed["pairs"] if pair["threshold"] == threshold]
    by_week: dict[int, list[dict[str, Any]]] = {}
    for pair in head_pairs:
        by_week.setdefault(pair["weeks"], []).append(pair)
    stated_weeks: int | None = None
    pair_date: str | None = None
    official_text: str | None = None
    conflict_weeks: list[int] = sorted(by_week)
    if len(by_week) == 1:
        stated_weeks = conflict_weeks[0]
    elif len(by_week) > 1:
        dated_weeks = [w for w, ps in by_week.items() if any(p["date"] for p in ps)]
        if len(dated_weeks) == 1:
            stated_weeks = dated_weeks[0]
        else:
            # Tie-break by the archive weeks on the article's chart date.
            for candidate in (early_hit, derived_pub):
                if not candidate:
                    continue
                at_candidate = _seen_weeks_at(seen, candidate)
                if at_candidate in by_week:
                    stated_weeks = at_candidate
                    break
            if stated_weeks is None:
                near = [w for w in by_week if _seen_weeks_near(seen, w, pub_date)]
                if len(near) == 1:
                    stated_weeks = near[0]
    if stated_weeks is not None:
        selected = by_week[stated_weeks]
        pair_date = next((p["date"] for p in selected if p["date"]), None)
        official_text = next((p["context"] for p in selected if p["context"]), None)

    # ---- headline chart date --------------------------------------------
    date_basis = ""
    if pair_date:
        headline_date, date_basis = pair_date, "explicit_chart_date"
    elif stated_weeks is not None and seen:
        matched_date = _seen_weeks_near(seen, stated_weeks, pub_date)
        if matched_date:
            headline_date, date_basis = matched_date, "chart_week_match"
        else:
            headline_date = ""
            date_basis = ""
    else:
        headline_date, date_basis = "", ""
    if not headline_date:
        if early_hit:
            headline_date, date_basis = early_hit, "body_explicit"
        else:
            headline_date, date_basis = derived_pub, "derived_publication"

    # ---- headline weeks + basis -----------------------------------------
    basis: str | None = None
    weeks: int | None = None
    anchor: dict[str, Any] | None = None
    unresolved_reason: str | None = None
    if stated_weeks is not None:
        weeks, basis = stated_weeks, "official_stated"
    elif headline_date in charts:
        rows = charts[headline_date]
        hit = None
        for row in rows:
            if norm(row["title"]) == norm(title) and artist_matches(artist, row["artist"]):
                hit = row
                break
        if hit is None:
            candidates = [
                row
                for row in rows
                if (
                    match_title(row["title"]) == match_title(title)
                    or match_base(row["title"]) == match_base(title)
                )
                and artist_matches(artist, row["artist"])
            ]
            if len(candidates) == 1:
                hit = candidates[0]
        if hit is not None:
            weeks, basis = hit["weeks"], "official_chart"
            stream_title, stream_artist = hit["title"], hit["artist"]
        elif stream_key is not None:
            prior = [(day, value) for day, value in seen if day <= headline_date and value is not None]
            if prior:
                anchor_date, anchor_weeks = prior[-1]
                weeks, basis = anchor_weeks, "computed_chart"
                anchor = {"date": anchor_date, "weeks": anchor_weeks}
            else:
                unresolved_reason = "first_stream_appearance_after_event"
    else:
        unresolved_reason = "chart_page_not_published"
    if weeks is None and unresolved_reason is None:
        unresolved_reason = (
            "never_on_streaming_chart_in_window"
            if stream_key is None
            else "first_stream_appearance_after_event"
        )

    headline = {
        "title": title,
        "artist": artist,
        "threshold": threshold,
        "weeks": weeks,
        "date": headline_date,
        "basis": basis,
        "date_basis": date_basis,
        "official_text": official_text,
        "anchor": anchor,
        "unresolved_reason": unresolved_reason,
        "stream_title": stream_title,
        "stream_artist": stream_artist,
        "article_role": "headline",
        "conflict_weeks": conflict_weeks if len(conflict_weeks) > 1 else None,
    }

    # ---- retrospective ladder pairs (threshold < headline threshold) ----
    ladder_pairs: dict[int, list[dict[str, Any]]] = {}
    for pair in parsed["pairs"]:
        if pair["threshold"] >= threshold:
            continue
        ladder_pairs.setdefault(pair["threshold"], []).append(pair)
    head_arch_weeks = _seen_weeks_at(seen, headline_date) if seen else None
    new_definition = (
        stated_weeks is not None
        and head_arch_weeks is not None
        and stated_weeks != head_arch_weeks
    )
    ladder: list[dict[str, Any]] = []
    for th, pairs in sorted(ladder_pairs.items()):
        weeks_set = sorted({pair["weeks"] for pair in pairs})
        if len(weeks_set) != 1:
            dated = sorted({pair["weeks"] for pair in pairs if pair["date"]})
            if len(dated) != 1:
                continue
            pair_weeks = dated[0]
        else:
            pair_weeks = weeks_set[0]
        selected = next((p for p in pairs if p["weeks"] == pair_weeks), pairs[0])
        ladder_date = selected["date"]
        ladder_date_basis = "explicit_chart_date" if ladder_date else ""
        if not ladder_date and seen and not new_definition:
            ladder_date = _seen_week_date(seen, pair_weeks)
            if ladder_date:
                ladder_date_basis = "chart_week_lookup"
        if (
            not ladder_date
            and stated_weeks is not None
            and pair_weeks < stated_weeks
        ):
            delta_weeks = stated_weeks - pair_weeks
            if delta_weeks <= 400:
                ladder_date = (
                    date_cls.fromisoformat(headline_date) - timedelta(days=7 * delta_weeks)
                ).isoformat()
                ladder_date_basis = "derived_from_headline_week"
        if not ladder_date and seen and new_definition:
            ladder_date = _seen_week_date(seen, pair_weeks)
            if ladder_date:
                ladder_date_basis = "chart_week_lookup"
        if not ladder_date:
            continue
        if ladder_date > headline_date:
            continue
        ladder.append(
            {
                "title": title,
                "artist": artist,
                "threshold": th,
                "weeks": pair_weeks,
                "date": ladder_date,
                "basis": "official_stated",
                "date_basis": ladder_date_basis,
                "official_text": selected["context"],
                "anchor": None,
                "unresolved_reason": None,
                "stream_title": stream_title,
                "stream_artist": stream_artist,
                "article_role": "ladder",
                "conflict_weeks": None,
            }
        )
    return {"headline": headline, "ladder": ladder}


# --------------------------------------------------------------------------
# Curated official_stated events (hand-verified single-song articles)
# --------------------------------------------------------------------------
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


# --------------------------------------------------------------------------
# Songs (schema 2: sparse trace + aggregate facts)
# --------------------------------------------------------------------------
def build_song_records(
    charts: list[dict[str, Any]],
    statuses: list[dict[str, Any]],
    events: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    dates = [chart["date"] for chart in charts]
    weeks_total = len(dates)
    latest_date = dates[-1]
    records: dict[str, dict[str, Any]] = {}

    for week_index, chart in enumerate(charts):
        for entry in chart["entries"]:
            record = records.setdefault(
                entry["id"],
                {
                    "id": entry["id"],
                    "title": entry["title"],
                    "artist": entry["artist"],
                    "has_history": True,
                    "trace": [],
                    "_weeks_on_chart": None,
                    "_source": chart["url"],
                },
            )
            step: list[int] = [week_index, entry["rank"]]
            if entry["points"] is not None:
                step.append(entry["points"])
            record["trace"].append(step)
            record["_weeks_on_chart"] = entry["weeks_on_chart"]

    for record in records.values():
        trace = record["trace"]
        indices = [step[0] for step in trace]
        ranks = [step[1] for step in trace]
        points = [step[2] for step in trace if len(step) > 2]
        peak = min(ranks)
        runs = 1 + sum(
            1 for a, b in zip(indices, indices[1:]) if b - a > 1
        )
        weeks_on_chart = record.pop("_weeks_on_chart")
        record.update(
            {
                "first_date": dates[indices[0]],
                "last_date": dates[indices[-1]],
                "latest_rank": ranks[-1],
                "peak": peak,
                "peak_date": dates[indices[ranks.index(peak)]],
                "weeks_in_window": len(trace),
                "weeks_on_chart": weeks_on_chart,
                "top10_weeks": sum(1 for rank in ranks if rank <= 10),
                "top3_weeks": sum(1 for rank in ranks if rank <= 3),
                "longest_run": max(_consecutive_run_lengths(indices), default=0),
                "reentries": runs - 1,
                "points_max": max(points) if points else None,
                "points_available_weeks": len(points),
                "is_new": bool(
                    indices[-1] == weeks_total - 1 and weeks_on_chart == 1
                ),
            }
        )
        record.setdefault("status_highest", None)

    # status rows (1,050 official 1億+ songs) — attach or create.
    for status in statuses:
        record = records.get(status["id"])
        if record is None:
            records[status["id"]] = {
                "id": status["id"],
                "title": status["title"],
                "artist": status["artist"],
                "has_history": False,
                "trace": [],
                "status_highest": status["highest"],
                "source": SPECIAL_URL,
            }
            continue
        record["status_highest"] = status["highest"]

    # songs that only have dated milestone events keep a minimal record too.
    for event in events:
        if event["song_id"] in records:
            continue
        records[event["song_id"]] = {
            "id": event["song_id"],
            "title": event["title"],
            "artist": event["artist"],
            "has_history": False,
            "trace": [],
            "status_highest": None,
            "source": event["source"],
        }

    ordered: dict[str, dict[str, Any]] = {}
    history_order = [
        "id", "title", "artist", "has_history", "trace",
        "first_date", "last_date", "latest_rank", "peak", "peak_date",
        "weeks_in_window", "weeks_on_chart", "top10_weeks", "top3_weeks",
        "longest_run", "reentries", "points_max", "points_available_weeks",
        "is_new", "status_highest", "source",
    ]
    simple_order = ["id", "title", "artist", "has_history", "trace", "status_highest", "source"]
    for key in sorted(
        records,
        key=lambda k: (-records[k].get("weeks_in_window", 0), records[k]["title"]),
    ):
        raw = records[key]
        raw["source"] = raw.pop("_source") if "_source" in raw else raw.get("source")
        raw.pop("badges", None)
        raw.setdefault("status_highest", None)
        if raw["has_history"]:
            ordered[key] = {field: raw.get(field) for field in history_order}
        else:
            ordered[key] = {field: raw.get(field) for field in simple_order}
    return ordered


def _consecutive_run_lengths(indices: list[int]) -> list[int]:
    lengths: list[int] = []
    run = 1
    for a, b in zip(indices, indices[1:]):
        if b - a == 1:
            run += 1
        else:
            lengths.append(run)
            run = 1
    if indices:
        lengths.append(run)
    return lengths


def _badges(record: dict[str, Any]) -> list[str]:
    badges: list[str] = []
    if record["latest_rank"] is not None and record["latest_rank"] <= 10:
        badges.append("top10")
    if record["is_new"]:
        badges.append("new_entry")
    if record["points_available_weeks"] >= 4:
        badges.append("points_trace")
    if record["peak"] == 1:
        badges.append("number_one")
    return badges


def _badges(record: dict[str, Any]) -> list[str]:
    """Legacy helper kept out of the payload: badges are derived in the UI."""
    badges: list[str] = []
    if record["latest_rank"] is not None and record["latest_rank"] <= 10:
        badges.append("top10")
    if record["is_new"]:
        badges.append("new_entry")
    if record["points_available_weeks"] >= 4:
        badges.append("points_trace")
    if record["peak"] == 1:
        badges.append("number_one")
    return badges


# --------------------------------------------------------------------------
# main build
# --------------------------------------------------------------------------
def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(timezone.utc).isoformat()
    print("1/5 Hot 100 window")
    charts = [chart for chart in load_hot100_window() if chart["date"] <= WINDOW_END]
    window_dates = [chart["date"] for chart in charts]
    latest = charts[-1]
    previous = charts[-2]

    print("2/5 weekly streaming surveys + milestone news search")
    articles = load_summary_articles()
    summary_raw = parse_summary_events(articles)
    milestone_news = load_milestone_news()
    milestone_articles = [
        parsed for item in milestone_news if (parsed := parse_milestone_article(item))
    ]
    print(
        f"  milestone articles parsed: {len(milestone_articles)} "
        f"(from {len(milestone_news)} search items)"
    )

    print("3/5 Streaming Songs weekly charts + resolution")
    fetch_streaming_window()
    streaming_charts = load_streaming_charts()
    streaming_index = build_streaming_index(streaming_charts)
    resolved_summary = resolve_summary_events(summary_raw, streaming_charts, streaming_index)
    streaming_payload = build_streaming_payload(streaming_charts, generated_at)

    print("4/5 special page + merge events")
    special_page = fetch(SPECIAL_URL, "special_5087.html")
    special_date_match = re.search(r"(\d{4})/(\d{2})/(\d{2})", special_page)
    special_date = (
        "-".join(special_date_match.groups()) if special_date_match else "2026-12-15"
    )
    statuses = parse_special(special_page)
    status_by_title: dict[str, list[dict[str, Any]]] = {}
    status_by_loose: dict[str, list[dict[str, Any]]] = {}
    status_by_base: dict[str, list[dict[str, Any]]] = {}
    for item in statuses:
        status_by_title.setdefault(norm(item["title"]), []).append(item)
        status_by_loose.setdefault(match_title(item["title"]), []).append(item)
        status_by_base.setdefault(match_base(item["title"]), []).append(item)

    def find_status(title: str, artist: str) -> dict[str, Any] | None:
        for key_pool in (
            status_by_title.get(norm(title), []),
            status_by_loose.get(match_title(title), []),
            status_by_base.get(match_base(title), []),
        ):
            matched = [item for item in key_pool if artist_matches(artist, item["artist"])]
            if len(matched) == 1:
                return matched[0]
        alias_target = ARTICLE_TITLE_ALIASES.get(
            (match_title(title), artist_identity(artist))
        )
        if alias_target:
            matched = [
                item
                for item in status_by_loose.get(match_title(alias_target), [])
                if artist_matches(artist, item["artist"])
            ]
            if len(matched) == 1:
                return matched[0]
        return None

    # Hot 100 window lookup for event → song_id (so event songs reuse chart ids).
    window_records = build_song_records(charts, [], [])
    window_lookup: dict[tuple[str, str], str] = {}
    for record in window_records.values():
        window_lookup[(norm(record["title"]), norm(record["artist"]))] = record["id"]

    def resolve_song_id(title: str, artist: str) -> tuple[str, int | None]:
        status = find_status(title, artist)
        if status:
            return status["id"], status["highest"]
        hit = window_lookup.get((norm(title), norm(artist)))
        if hit:
            return hit, None
        return song_id(title, artist), None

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
                "source_type": "individual_article",
                "source_role": "featured",
                "source": NEWS_URL.format(news_id=item["news_id"]),
                "official_text": item["official_text"],
                "confidence": "high",
                "status_highest": status["highest"] if status else item["threshold"],
            }
        )

    summary_events: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, int]] = set()
    for raw in sorted(resolved_summary, key=lambda e: (e["chart_date"], e["threshold"])):
        sid, status_highest = resolve_song_id(raw["title"], raw["artist"])
        key = (sid, raw["threshold"])
        if key in seen_keys:
            continue
        seen_keys.add(key)
        has_weeks = raw["weeks"] is not None
        summary_events.append(
            {
                "song_id": sid,
                "title": raw["title"],
                "artist": raw["artist"],
                "threshold": raw["threshold"],
                "label": f"{raw['threshold']}億",
                "weeks": raw["weeks"],
                "date": raw["chart_date"],
                "basis": raw["basis"],
                "family": "chart_in" if has_weeks else None,
                "regime": regime_for(raw["chart_date"]),
                "cohort": "unknown",
                "source_type": "weekly_summary",
                "source": NEWS_URL.format(news_id=raw["news_id"]),
                "date_basis": raw["date_basis"],
                "release_date": raw["release_date"],
                "anchor": raw["anchor"],
                "stream_title": raw.get("stream_title"),
                "stream_artist": raw.get("stream_artist"),
                "unresolved_reason": raw["unresolved_reason"],
                "confidence": "medium" if has_weeks else "low",
                "status_highest": status_highest,
            }
        )

    # ---- individual milestone articles → headline + ladder events -------
    article_events: list[dict[str, Any]] = []
    unmatched_articles: list[str] = []
    stated_conflicts: list[str] = []
    resolved_roles: Counter[str] = Counter()
    resolved_basis: Counter[str] = Counter()
    article_stated_seen: dict[tuple[str, int], tuple[int, str, str]] = {}
    for parsed in sorted(milestone_articles, key=lambda entry: entry["published"]):
        status = find_status(parsed["title"], parsed["artist"])
        if status is None:
            unmatched_articles.append(f"{parsed['artist']}「{parsed['title']}」({parsed['news_id']})")
            continue
        resolved = resolve_milestone_article(parsed, streaming_charts, streaming_index)
        candidates = [resolved["headline"], *resolved["ladder"]]
        for ev in candidates:
            key = (status["id"], ev["threshold"])
            if ev["basis"] == "official_stated":
                prev_stated = article_stated_seen.get(key)
                if prev_stated and prev_stated[0] != ev["weeks"]:
                    stated_conflicts.append(
                        f"{status['title']} {ev['threshold']}億: {prev_stated[0]}周({prev_stated[1]}) "
                        f"vs {ev['weeks']}周({parsed['news_id']})"
                    )
                    continue  # keep the earlier published official statement
                article_stated_seen[key] = (ev["weeks"], parsed["news_id"], ev["date"])
            has_weeks = ev["weeks"] is not None
            resolved_roles[ev["article_role"]] += 1
            resolved_basis[ev["basis"]] += 1
            article_events.append(
                {
                    "song_id": status["id"],
                    "title": status["title"],
                    "artist": status["artist"],
                    "threshold": ev["threshold"],
                    "label": f"{ev['threshold']}億",
                    "weeks": ev["weeks"],
                    "date": ev["date"],
                    "basis": ev["basis"],
                    "family": "chart_in" if has_weeks else None,
                    "regime": regime_for(ev["date"]),
                    "cohort": "unknown",
                    "source_type": "individual_article",
                    "source_role": ev["article_role"],
                    "source": NEWS_URL.format(news_id=parsed["news_id"]),
                    "date_basis": ev["date_basis"],
                    "release_date": None,
                    "anchor": ev["anchor"],
                    "stream_title": ev["stream_title"],
                    "stream_artist": ev["stream_artist"],
                    "unresolved_reason": ev["unresolved_reason"],
                    "official_text": ev["official_text"],
                    "confidence": "high" if ev["basis"] == "official_stated" else (
                        "medium" if has_weeks else "low"
                    ),
                    "status_highest": status["highest"],
                }
            )
    print(
        f"  milestone article events: {len(article_events)} "
        f"(roles {dict(resolved_roles)}, basis {dict(resolved_basis)}); "
        f"unmatched titles: {len(unmatched_articles)}"
    )
    if unmatched_articles:
        print("   unmatched sample:", unmatched_articles[:8])
    if stated_conflicts:
        print(f"   stated conflicts skipped: {len(stated_conflicts)}")
        for line in stated_conflicts[:8]:
            print("    !", line)

    # ---- unified merge: evidence strength wins on (song_id, threshold) ---
    basis_rank = {"official_stated": 3, "official_chart": 2, "computed_chart": 1, None: 0}
    merged: dict[tuple[str, int], dict[str, Any]] = {}
    merge_stats: Counter[str] = Counter()

    def merge_event(event: dict[str, Any]) -> None:
        key = (event["song_id"], event["threshold"])
        old = merged.get(key)
        if old is None:
            merged[key] = event
            merge_stats["added"] += 1
            return
        old_rank = basis_rank.get(old.get("basis"), 0)
        new_rank = basis_rank.get(event.get("basis"), 0)
        if new_rank > old_rank or (
            new_rank == old_rank and old.get("weeks") is None and event.get("weeks") is not None
        ):
            # keep curated featured metadata if it was equal evidence and curated
            if old.get("source_role") == "featured" and new_rank == old_rank:
                merge_stats["duplicate"] += 1
                return
            merged[key] = event
            merge_stats["replaced"] += 1
            return
        merge_stats["duplicate"] += 1

    for event in featured_events:
        merge_event(event)
    for event in summary_events:
        merge_event(event)
    for event in article_events:
        merge_event(event)
    all_events = sorted(
        merged.values(),
        key=lambda event: (event["date"], event["threshold"], event["title"]),
        reverse=True,
    )
    status_by_id = {item["id"]: item for item in statuses}
    for event in all_events:
        status = status_by_id.get(event["song_id"])
        if status is not None:
            event["title"] = status["title"]
            event["artist"] = status["artist"]
    print(
        f"  events merged: {len(featured_events)} featured + {len(summary_events)} survey "
        f"+ {len(article_events)} article candidates → {len(all_events)} unique "
        f"({dict(merge_stats)})"
    )

    # ---- chart.json ------------------------------------------------------
    latest_ids = {entry["id"] for entry in latest["entries"]}
    previous_ids = {entry["id"] for entry in previous["entries"]}
    exits = len(previous_ids - latest_ids)
    new_count = sum(1 for entry in latest["entries"] if entry["is_new"])
    previous_top10 = {entry["id"] for entry in previous["entries"] if entry["rank"] <= 10}
    top10 = [entry for entry in latest["entries"] if entry["rank"] <= 10]
    top10_retention = sum(entry["id"] in previous_top10 for entry in top10)
    top10_exits = len(previous_top10 - {entry["id"] for entry in top10})
    points_count = sum(entry["points"] is not None for entry in latest["entries"])

    # weekly pulse series (new / exits / top10 retention / turnover)
    weekly_pulse: list[dict[str, Any]] = []
    for index in range(1, len(charts)):
        prev_chart, chart = charts[index - 1], charts[index]
        prev_chart_top10 = {
            entry["id"] for entry in prev_chart["entries"] if entry["rank"] <= 10
        }
        new_n = sum(1 for entry in chart["entries"] if entry["is_new"])
        weekly_pulse.append(
            {
                "date": chart["date"],
                "new": new_n,
                "exits": len({entry["id"] for entry in prev_chart["entries"]} - {entry["id"] for entry in chart["entries"]}),
                "top10_retention": sum(
                    entry["id"] in prev_chart_top10
                    for entry in chart["entries"]
                    if entry["rank"] <= 10
                ),
                "turnover": round(new_n / 100, 2),
            }
        )

    # dense sparklines over the whole window for the latest week's 100 entries
    for entry in latest["entries"]:
        record = window_records[entry["id"]]
        dense: list[int | None] = [None] * len(window_dates)
        for week_index, rank, *_ in record["trace"]:
            dense[week_index] = rank
        entry["sparkline"] = dense
        entry["peak"] = record["peak"]
        entry["points_available_weeks"] = record["points_available_weeks"]
        entry["weeks_in_window"] = record["weeks_in_window"]

    # compact archive: every week's 100 positions, official fields only.
    # row = [songIndex, rank, points|null, previous_rank|null, is_new(0/1), weeks_on_chart|null]
    archive_song_ids: list[str] = []
    archive_song_index: dict[str, int] = {}
    archive_weeks: list[list[list[int | None]]] = []
    for week_chart in charts:
        rows: list[list[int | None]] = []
        for entry in sorted(week_chart["entries"], key=lambda item: item["rank"]):
            song_idx = archive_song_index.get(entry["id"])
            if song_idx is None:
                song_idx = len(archive_song_ids)
                archive_song_index[entry["id"]] = song_idx
                archive_song_ids.append(entry["id"])
            rows.append(
                [
                    song_idx,
                    entry["rank"],
                    entry["points"],
                    entry["previous_rank"],
                    1 if entry["is_new"] else 0,
                    entry["weeks_on_chart"],
                ]
            )
        if len(rows) != 100:
            raise ValueError(f"archive week {week_chart['date']} has {len(rows)} rows")
        archive_weeks.append(rows)
    archive = {
        "dates": window_dates,
        "song_ids": archive_song_ids,
        "weeks": archive_weeks,
    }

    chart_payload = {
        "schema": 3,
        "chart": "hot100",
        "chart_label": "JAPAN HOT 100",
        "date": latest["date"],
        "source": latest["url"],
        "source_root": CHART_URL,
        "fetched_at": generated_at,
        "coverage": {
            "entries": len(latest["entries"]),
            "points_published": points_count,
            "points_ratio": round(points_count / len(latest["entries"]), 3),
            "weeks_in_window": len(charts),
            "window_from": window_dates[0],
            "window_to": window_dates[-1],
            "note": "Billboard JAPAN 公开页仅对前 50 名显示综合点数；51–100 名保留名次，不补零、不估算。",
        },
        "summary": {
            "new": new_count,
            "exits": exits,
            "top10_retention": top10_retention,
            "top10_exits": top10_exits,
            "turnover": round(new_count / 100, 3),
        },
        "weekly": weekly_pulse,
        "entries": latest["entries"],
    }
    print("5/5 writing JSON")
    write_json("chart.json", chart_payload)
    # v0.8: the full per-week archive lives in its own lazy-loaded file so the
    # 416-week Hot 100 archive never enters the main bundle.
    write_json("hot100_archive.json", {"schema": 1, **archive})
    write_json("streaming.json", streaming_payload)

    # ---- songs.json ------------------------------------------------------
    # events used only to seed minimal records for songs outside chart/status.
    song_records = build_song_records(charts, statuses, all_events)
    songs_payload = {
        "schema": 2,
        "generated_at": generated_at,
        "window": {
            "from": window_dates[0],
            "to": window_dates[-1],
            "weeks": len(window_dates),
        },
        "dates": window_dates,
        "songs": song_records,
    }
    write_json("songs.json", songs_payload)

    # ---- milestones.json -------------------------------------------------
    event_counts_by_song = Counter(event["song_id"] for event in all_events)
    status_payload = [
        {
            "id": item["id"],
            "title": item["title"],
            "artist": item["artist"],
            "highest": item["highest"],
            "label": f"{item['highest']}億",
            "featured": any(event["song_id"] == item["id"] for event in featured_events),
            "in_window_chart": item["id"] in window_records,
            "event_count": event_counts_by_song.get(item["id"], 0),
        }
        for item in statuses
    ]
    distribution = Counter(item["highest"] for item in statuses)
    basis_counter = Counter(event["basis"] for event in all_events)
    unresolved_counter = Counter(
        event.get("unresolved_reason")
        for event in all_events
        if event["weeks"] is None
    )
    threshold_rows = []
    for threshold in sorted({event["threshold"] for event in all_events}):
        group = [event for event in all_events if event["threshold"] == threshold]
        threshold_rows.append(
            {
                "threshold": threshold,
                "label": f"{threshold}億",
                "events": len(group),
                "with_weeks": sum(1 for event in group if event["weeks"] is not None),
                "official": sum(
                    1
                    for event in group
                    if event["basis"] in ("official_stated", "official_chart")
                ),
                "computed": sum(1 for event in group if event["basis"] == "computed_chart"),
                "unresolved": sum(1 for event in group if event["weeks"] is None),
            }
        )
    dated_status_songs = sum(
        1 for item in statuses if event_counts_by_song.get(item["id"])
    )
    summary_weeks = sorted({event["chart_date"] for event in resolved_summary})
    milestones_payload = {
        "schema": 2,
        "generated_at": generated_at,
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
            "events": len(all_events),
            "events_with_weeks": sum(1 for event in all_events if event["weeks"] is not None),
            "events_unresolved": sum(1 for event in all_events if event["weeks"] is None),
            "event_songs": len({event["song_id"] for event in all_events}),
            "dated_status_songs": dated_status_songs,
            "basis": [
                {"basis": basis, "label": label, "count": basis_counter.get(basis, 0)}
                for basis, label in (
                    ("official_stated", "官方明示周数"),
                    ("official_chart", "突破周官方在榜数"),
                    ("computed_chart", "按在榜周推算"),
                )
            ],
            "thresholds": threshold_rows,
            "articles": {
                "weekly_surveys": len(articles),
                "weekly_survey_weeks": len(summary_weeks),
                "weekly_from": summary_weeks[0] if summary_weeks else None,
                "weekly_to": summary_weeks[-1] if summary_weeks else None,
                "featured": len(featured_events),
                "individual_articles": len(milestone_articles),
                "individual_matched": len(milestone_articles) - len(unmatched_articles),
                "individual_headline_events": sum(
                    1 for event in all_events
                    if event.get("source_type") == "individual_article"
                    and event.get("source_role") == "headline"
                ),
                "individual_ladder_events": sum(
                    1 for event in all_events
                    if event.get("source_type") == "individual_article"
                    and event.get("source_role") == "ladder"
                ),
                "individual_from": milestone_articles[0]["published"][:10].replace("/", "-") if milestone_articles else None,
                "individual_to": milestone_articles[-1]["published"][:10].replace("/", "-") if milestone_articles else None,
            },
            "streaming_window": {
                "from": STREAMING_START,
                "to": STREAMING_END,
                "weeks": len(streaming_charts),
            },
            "unresolved_reasons": dict(unresolved_counter),
        },
        "regimes": [
            {"id": "S1", "from": "2017-01-02", "to": "2021-06-23", "scope": "top100"},
            {"id": "S2", "from": "2021-06-30", "to": "2025-06-25", "scope": "top300"},
            {"id": "S3", "from": "2025-07-02", "to": None, "scope": "top300_plus_outside"},
        ],
        "featured": featured_events,
        "events": all_events,
        "status": status_payload,
    }
    write_json("milestones.json", milestones_payload)

    print(
        f"done: {len(song_records)} songs, {len(statuses)} statuses, "
        f"{len(all_events)} events "
        f"({milestones_payload['summary']['events_with_weeks']} with weeks)"
    )


if __name__ == "__main__":
    main()