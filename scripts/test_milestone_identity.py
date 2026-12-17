"""Identity-safety tests for streaming chart-in milestone resolution.

Run: python -m unittest scripts.test_milestone_identity
(or: python scripts/test_milestone_identity.py)
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fetch_seed_data as seed  # noqa: E402


def make_row(rank: int, title: str, artist: str, weeks: int | None) -> dict:
    return {
        "rank": rank,
        "title": title,
        "artist": artist,
        "weeks": weeks,
        "previous_rank": None,
        "is_new": False,
    }


def make_event(title: str, artist: str, chart_date: str) -> dict:
    return {
        "title": title,
        "artist": artist,
        "threshold": 1,
        "chart_date": chart_date,
        "news_id": "test",
        "date_basis": "period_end",
        "release_date": None,
        "regime": seed.regime_for(chart_date),
    }


class ArtistIdentityTests(unittest.TestCase):
    def test_same_title_different_artist_stays_unresolved(self) -> None:
        charts = {
            "2019-02-13": [make_row(1, "I LOVE YOU", "クリス・ハート", 41)],
            "2020-01-01": [make_row(1, "I LOVE YOU", "クリス・ハート", 60)],
        }
        index = seed.build_streaming_index(charts)
        events = [make_event("I LOVE YOU", "尾崎豊", "2020-01-01")]
        resolved = seed.resolve_summary_events(events, charts, index)
        self.assertEqual(len(resolved), 1)
        self.assertIsNone(resolved[0]["weeks"])
        self.assertIsNone(resolved[0]["basis"])
        self.assertEqual(resolved[0]["unresolved_reason"], "never_on_streaming_chart_in_window")
        self.assertIsNone(seed.find_streaming_key("I LOVE YOU", "尾崎豊", index))

    def test_same_title_different_artist_with_distinct_base_title_stays_unresolved(self) -> None:
        charts = {
            "2020-01-01": [make_row(1, "花火 (feat. someone)", "aiko", 12)],
        }
        index = seed.build_streaming_index(charts)
        self.assertIsNone(seed.find_streaming_key("花火", "ちゃんみな", index))

    def test_same_title_same_artist_computes_weeks(self) -> None:
        charts = {
            "2019-02-13": [make_row(1, "I LOVE YOU", "クリス・ハート", 41)],
            "2020-01-01": [make_row(1, "I LOVE YOU", "クリス・ハート", 60)],
        }
        index = seed.build_streaming_index(charts)
        charts["2020-06-03"] = [make_row(1, "別の曲", "別の歌手", 1)]
        index = seed.build_streaming_index(charts)
        events = [make_event("I LOVE YOU", "クリス・ハート", "2020-06-03")]
        resolved = seed.resolve_summary_events(events, charts, index)
        self.assertEqual(resolved[0]["weeks"], 60)
        self.assertEqual(resolved[0]["basis"], "computed_chart")
        self.assertEqual(resolved[0]["anchor"], {"date": "2020-01-01", "weeks": 60})

    def test_parenthetical_artist_alias_still_matches(self) -> None:
        charts = {
            "2020-01-01": [make_row(1, "残響散歌", "Aimer(エメ)", 100)],
            "2025-09-03": [make_row(1, "別の曲", "別の歌手", 1)],
        }
        index = seed.build_streaming_index(charts)
        self.assertEqual(
            seed.find_streaming_key("残響散歌", "Aimer", index),
            (seed.norm("残響散歌"), seed.norm("Aimer(エメ)")),
        )
        events = [make_event("残響散歌", "Aimer", "2025-09-03")]
        resolved = seed.resolve_summary_events(events, charts, index)
        self.assertEqual(resolved[0]["weeks"], 100)
        self.assertEqual(resolved[0]["basis"], "computed_chart")

    def test_multiple_artists_same_title_uses_own_identity_or_none(self) -> None:
        charts = {
            "2020-01-01": [
                make_row(1, "栞", "SEKAI NO OWARI", 5),
                make_row(2, "栞", "クリープハイプ", 3),
            ],
        }
        index = seed.build_streaming_index(charts)
        # exact identity resolves to its own record, never the other artist
        self.assertEqual(
            seed.find_streaming_key("栞", "クリープハイプ", index),
            (seed.norm("栞"), seed.norm("クリープハイプ")),
        )
        self.assertEqual(
            seed.find_streaming_key("栞", "SEKAI NO OWARI", index),
            (seed.norm("栞"), seed.norm("SEKAI NO OWARI")),
        )
        # a third artist with the same title is not guessed
        self.assertIsNone(seed.find_streaming_key("栞", "別の歌手", index))


class ShippedMilestoneDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        data = json.loads((ROOT / "src" / "data" / "milestones.json").read_text(encoding="utf-8"))
        cls.events = data["events"]

    def test_ozaki_yutaka_i_love_you_has_no_borrowed_weeks(self) -> None:
        matches = [
            e for e in self.events
            if e["title"] == "I LOVE YOU" and e["artist"] == "尾崎豊"
        ]
        self.assertTrue(matches, "expected 尾崎豊「I LOVE YOU」 event in milestones.json")
        for event in matches:
            self.assertIsNone(event["weeks"])
            self.assertIsNone(event["basis"])
            self.assertIsNone(event["anchor"])
            self.assertEqual(event["unresolved_reason"], "never_on_streaming_chart_in_window")

    def test_resolved_events_never_pair_a_different_artist(self) -> None:
        for event in self.events:
            if event.get("weeks") is None:
                continue
            stream_artist = event.get("stream_artist")
            if not stream_artist:
                continue
            self.assertTrue(
                seed.artist_matches(event["artist"], stream_artist),
                f"artist mismatch: {event['title']} {event['artist']} vs {stream_artist}",
            )


if __name__ == "__main__":
    unittest.main()