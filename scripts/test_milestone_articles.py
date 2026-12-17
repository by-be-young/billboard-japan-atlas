import json
import unittest

from scripts import fetch_seed_data as seed


class MilestoneArticleParserTests(unittest.TestCase):
    def test_feat_and_alias_matching(self):
        self.assertEqual(
            seed.match_base("点描の唄 feat.井上苑子"),
            seed.match_base("点描の唄 (feat. 井上苑子)"),
        )
        self.assertEqual(
            seed.match_base("Curtain Call feat.Taka"),
            seed.match_base("Curtain Call (feat. Taka)"),
        )
        self.assertEqual(
            seed.artist_identity("MAISONdes feat.和ぬか, asmi"),
            seed.artist_identity("MAISONdes"),
        )
        self.assertEqual(
            seed.artist_identity("ザ・キッド・ラロイxジャスティン・ビーバー"),
            seed.artist_identity("The Kid LAROI & Justin Bieber"),
        )
        self.assertEqual(
            seed.ARTICLE_TITLE_ALIASES[
                (seed.match_title("シェイプ・オブ・ユー"), seed.artist_identity("エド・シーラン"))
            ],
            "Shape of You",
        )
        self.assertEqual(
            seed.ARTICLE_TITLE_ALIASES[
                (seed.match_title("バッド・ガイ"), seed.artist_identity("ビリー・アイリッシュ"))
            ],
            "bad guy",
        )

    def test_other_version_paragraph_topic_drops_cover_weeks(self):
        text = (
            "「猫」は、DISH//が2017年にリリースした楽曲。"
            "北村匠海がメンバーのアレンジによる「猫 ～THE FIRST TAKE ver.～」を披露した。"
            "当チャートではチャートイン32週目の12月14日付で累計1億回再生を突破している。\n"
            "「猫 ～THE FIRST TAKE ver.～」のヒットにより、オリジナル音源の「猫」にも注目が集まった。"
            "今回の1億回突破はチャートイン37週目での記録となる。"
        )
        pairs = seed.extract_week_pairs(text, "猫", 1)
        self.assertEqual([(p["weeks"], p["threshold"]) for p in pairs], [(37, 1)])

    def test_multi_song_article_continuation_dropped(self):
        text = (
            "「115万キロのフィルム」は、チャートイン83週目で総再生回数2億回超えを達成した。"
            "一方「イエスタデイ」は、2019年9月11日より配信がスタートした。"
            "同曲は、チャートイン27週目で1億回を突破し、チャートイン66週目となる当週、2億回を突破した。\n"
        )
        pairs = seed.extract_week_pairs(text, "115万キロのフィルム", 2)
        self.assertEqual([(p["weeks"], p["threshold"]) for p in pairs], [(83, 2)])

    def test_work_title_quote_is_not_other_song(self):
        text = (
            "「紅蓮華」は、アニメ「鬼滅の刃」のオープニングテーマ。"
            "チャートイン29週目となる2020年5月18日付で累計1億回を突破した。"
        )
        pairs = seed.extract_week_pairs(text, "紅蓮華", 1)
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["weeks"], 29)
        self.assertEqual(pairs[0]["threshold"], 1)

    def test_date_attachment_ignores_chart_entry_history(self):
        text = (
            "当チャートでは、2018年12月10日付に75位で初登場、"
            "2019年2月25日付以降はトップ100圏内をキープし続け、"
            "チャートイン85週目で1億回再生を達成した。"
        )
        pairs = seed.extract_week_pairs(text, "高嶺の花子さん", 1)
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["weeks"], 85)
        self.assertIsNone(pairs[0]["date"])


class ShippedMilestoneArticleDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open("src/data/milestones.json", encoding="utf-8") as handle:
            cls.data = json.load(handle)

    def events_for(self, title):
        return sorted(
            (event for event in self.data["events"] if event["title"] == title),
            key=lambda event: event["threshold"],
        )

    def test_all_parsed_articles_are_matched(self):
        articles = self.data["summary"]["articles"]
        self.assertEqual(articles["individual_matched"], articles["individual_articles"])
        self.assertGreaterEqual(articles["individual_articles"], 590)
        self.assertTrue(articles["individual_from"].startswith("2019-"))

    def test_tenjo_no_uta_ladder_includes_middle_thresholds(self):
        events = self.events_for("点描の唄 (feat. 井上苑子)")
        thresholds = [event["threshold"] for event in events]
        self.assertEqual(thresholds, [1, 3, 5, 6, 7, 8, 9, 10])

    def test_cover_version_and_multi_song_contamination_absent(self):
        neko = {event["threshold"]: event for event in self.events_for("猫")}
        self.assertEqual(neko[1]["weeks"], 37)
        film = {event["threshold"]: event for event in self.events_for("115万キロのフィルム")}
        self.assertEqual(film[2]["weeks"], 83)
        lila = {event["threshold"]: event for event in self.events_for("ライラック")}
        self.assertEqual(lila[8]["weeks"], 85)
        self.assertEqual(lila[8]["basis"], "official_stated")

    def test_takamine_first_event_has_correct_week_and_date(self):
        events = {event["threshold"]: event for event in self.events_for("高嶺の花子さん")}
        self.assertEqual(events[1]["weeks"], 85)
        self.assertEqual(events[1]["date"], "2020-09-02")

    def test_all_events_inside_streaming_window_and_unique_thresholds(self):
        seen = set()
        for event in self.data["events"]:
            self.assertGreaterEqual(event["date"], "2019-01-02")
            self.assertLessEqual(event["date"], "2026-12-16")
            key = (event["song_id"], event["threshold"])
            self.assertNotIn(key, seen)
            seen.add(key)


if __name__ == "__main__":
    unittest.main()