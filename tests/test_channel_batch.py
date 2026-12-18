import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from channel_batch import (
    build_summary,
    parse_channel_page,
    parse_relative_age_days,
    resolve_channel_page,
    run_batch,
)

NOW = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
V1, V2, V3 = "AAAAAAAAAAA", "BBBBBBBBBBB", "CCCCCCCCCCC"


def _lockup(vid, title, views, age):
    return {"lockupViewModel": {
        "contentId": vid,
        "metadata": {"lockupMetadataViewModel": {
            "title": {"content": title},
            "metadataRows": [{"metadataParts": [
                {"text": {"content": views}}, {"text": {"content": age}},
            ]}],
        }},
    }}


def _channel_html():
    data = {"contents": [
        _lockup(V1, "Como sobreviver 10 dias?", "100K views", "2 days ago"),
        _lockup(V2, "Vídeo antigo de 40 dias", "10K views", "40 days ago"),
        _lockup(V3, "Novo estudo revelado", "5K views", "3 days ago"),
        _lockup(V1, "Duplicado deve sair", "1K views", "2 days ago"),
    ]}
    return "<script>var ytInitialData = " + json.dumps(data) + ";</script>"


def _dossier(vid, published_iso, title="Como sobreviver 10 dias?"):
    return {
        "schema_version": "gci-012-youtube-dossier/1",
        "video_id": vid,
        "source_url": f"https://www.youtube.com/watch?v={vid}",
        "metadata": {
            "title_original": title, "channel_name": "Canal Teste",
            "published_at": published_iso, "duration_sec": 600,
            "view_count": 1000, "like_count": "não obtido",
        },
        "packaging": {
            "title": title, "title_length_chars": len(title),
            "title_has_question": "?" in title, "title_has_number": any(c.isdigit() for c in title),
            "thumbnail": {"status": "observado", "dimensions": [480, 360]},
            "chapters_count": 2,
            "chapters": [{"start_sec": 0, "label": "Abertura"}, {"start_sec": 60, "label": "Prova"}],
        },
        "transcript": {"status": "não obtido", "cue_count": None, "first_cues_sec": [], "last_cues_sec": []},
        "description_signals": {
            "present": True, "cta_subscribe_term": "inscreva-se",
            "sponsorship_terms": [], "affiliate_terms": [], "external_link_count": 1,
        },
        "comments": {"status": "não obtido", "count": "não obtido",
                     "loaded_rows": "não obtido", "readable_rows": "não obtido",
                     "text_signals": "não obtido"},
        "frames": {"status": "não obtido", "screenshots": [], "motion": "não obtido"},
        "narrative": {"chapters": [], "speech_cues": [], "motion_status": "não obtido", "audio_status": "não obtido"},
        "collection_errors": [],
        "limitations": [],
    }


def _fake_collect(vid):
    published = {
        V1: (NOW - timedelta(days=2)).isoformat().replace("+00:00", "Z"),
        V2: (NOW - timedelta(days=40)).isoformat().replace("+00:00", "Z"),
        V3: (NOW - timedelta(days=3)).isoformat().replace("+00:00", "Z"),
    }[vid]
    titles = {V1: "Como sobreviver 10 dias?", V2: "Antigo", V3: "Novo estudo revelado"}
    return _dossier(vid, published, titles[vid])


def _fake_browser(vid, frames_dir, duration):
    Path(frames_dir).mkdir(parents=True, exist_ok=True)
    return {
        "likes_count": 42, "comments_count": 9, "comments_loaded_rows": 20,
        "comments_readable_rows": 20, "transcript_rows": 12,
        "cue_first_sec": [0, 5], "cue_last_sec": [590], "cue_missing_timestamps": 0,
        "screenshots": [{"anchor_sec": 2, "observed_sec": 2.1, "file": f"{vid}-2.jpg"}],
        "errors": [],
    }


class TestDiscovery(unittest.TestCase):
    def test_resolve_and_parse(self):
        self.assertEqual(
            resolve_channel_page("@Arquivo_Jurássico"),
            "https://www.youtube.com/@Arquivo_Jur%C3%A1ssico/videos",
        )
        self.assertTrue(resolve_channel_page("https://www.youtube.com/@foo").endswith("/videos"))
        with self.assertRaises(ValueError):
            resolve_channel_page("https://www.youtube.com/watch?v=AAAAAAAAAAA")
        items = parse_channel_page(_channel_html(), "https://www.youtube.com/@x/videos")
        self.assertEqual([i["video_id"] for i in items], [V1, V2, V3])  # dedupe mantém o primeiro
        self.assertEqual(items[0]["published_text"], "2 days ago")
        self.assertEqual(items[0]["views_text"], "100K views")

    def test_relative_age_multilingue(self):
        self.assertEqual(parse_relative_age_days("2 days ago"), 2.0)
        self.assertEqual(parse_relative_age_days("há 3 dias"), 3.0)
        self.assertEqual(parse_relative_age_days("hace 2 semanas"), 14.0)
        self.assertEqual(parse_relative_age_days("vor 2 Wochen"), 14.0)
        self.assertIsNone(parse_relative_age_days("transmitido hoje"))


class TestRunBatch(unittest.TestCase):
    def test_window_browser_budget_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            summary = run_batch(
                ["@canalteste"], out, days=30, max_videos_per_channel=10,
                browser_limit=1, fetch_channel_html=lambda url: _channel_html(),
                collect_video=_fake_collect, run_browser_fn=_fake_browser, now=NOW,
            )
            by_slug = summary["channels"][0]
            self.assertEqual(by_slug["status"], "concluído")
            self.assertEqual(by_slug["discovered_count"], 3)
            self.assertEqual(by_slug["eligible_written"], 2)  # V2 fora da janela
            self.assertEqual(by_slug["examined_count"], 3)
            self.assertEqual(by_slug["remaining_not_examined"], 0)
            self.assertFalse(by_slug["truncation"]["capped"])
            statuses = {e["video_id"]: e["status"] for e in by_slug["videos"]}
            self.assertEqual(statuses[V1], "written")
            self.assertEqual(statuses[V3], "written")
            self.assertTrue(statuses[V2].startswith("excluded"))
            self.assertTrue((out / "canalteste" / f"{V1}.json").is_file())
            self.assertTrue((out / "canalteste" / f"{V1}.md").is_file())
            self.assertTrue((out / "progress.json").is_file())
            first = json.loads((out / "canalteste" / f"{V1}.json").read_text())
            second = json.loads((out / "canalteste" / f"{V3}.json").read_text())
            self.assertEqual(first["transcript"]["status"], "observado")   # gastou o budget
            self.assertEqual(second["transcript"]["status"], "não obtido")  # budget esgotado
            self.assertEqual(summary["aggregate"]["videos_analyzed"], 2)
            self.assertEqual(summary["aggregate"]["with_cta_subscribe"], 2)

            calls = []
            def exploding_collect(vid):
                calls.append(vid)
                raise AssertionError("não deve reprocessar dossiê existente")
            resumed = run_batch(
                ["@canalteste"], out, days=30, max_videos_per_channel=10,
                browser_limit=1, fetch_channel_html=lambda url: _channel_html(),
                collect_video=exploding_collect, run_browser_fn=_fake_browser, now=NOW,
            )
            self.assertEqual(calls, [])
            statuses2 = {e["video_id"]: e["status"] for e in resumed["channels"][0]["videos"]}
            self.assertEqual(statuses2[V1], "exists_resumed")

    def test_cap_truncation_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            summary = run_batch(
                ["@canalteste"], out, days=30, max_videos_per_channel=1,
                no_browser=True, fetch_channel_html=lambda url: _channel_html(),
                collect_video=_fake_collect, run_browser_fn=_fake_browser, now=NOW,
            )
            index = summary["channels"][0]
            self.assertEqual(index["discovered_count"], 3)
            self.assertEqual(index["examined_count"], 1)
            self.assertEqual(index["remaining_not_examined"], 2)
            self.assertTrue(index["truncation"]["capped"])
            self.assertEqual(summary["aggregate"]["channels_capped"], 1)
            self.assertEqual(summary["aggregate"]["remaining_not_examined_total"], 2)
            self.assertIn("Restantes não examinados", (out / "summary.md").read_text())

    def test_inaccessible_channel_continues(self):
        def fetch(url):
            if "bad" in url:
                raise OSError("offline")
            return _channel_html()
        with tempfile.TemporaryDirectory() as tmp:
            summary = run_batch(
                ["@bad", "@good"], Path(tmp) / "out", days=30, max_videos_per_channel=1,
                no_browser=True, fetch_channel_html=fetch,
                collect_video=_fake_collect, run_browser_fn=_fake_browser, now=NOW,
            )
            self.assertEqual(summary["channels"][0]["status"], "inacessível")
            self.assertEqual(summary["channels"][1]["status"], "concluído")

    def test_summary_signals_traceable(self):
        summary = build_summary([{"channel_slug": "canalteste", "dossier": _dossier(V1, NOW.isoformat())}])
        video = summary["videos"][0]
        self.assertEqual(video["source_url"], f"https://www.youtube.com/watch?v={V1}")
        self.assertTrue(video["signals"]["hooks"]["title_has_question"])
        self.assertEqual(video["signals"]["cta_sponsorship"]["cta_subscribe_term"], "inscreva-se")
        self.assertIn("sobreviver", video["signals"]["themes"]["terms"])
        self.assertEqual(video["signals"]["comments"]["text_signals"], "não obtido")


if __name__ == "__main__":
    unittest.main()
