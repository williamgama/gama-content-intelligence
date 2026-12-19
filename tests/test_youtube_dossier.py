import json
import unittest

from youtube_dossier import (
    collect_http,
    description_signals,
    finalize_dossier,
    merge_browser,
    normalize_video_id,
    parse_chapters,
    parse_timedtext_json3,
    render_markdown,
)
from youtube_dossier.cli import main as cli_main
from youtube_dossier.core import FetchResult


def _jpeg(width=32, height=16):
    return b"\xff\xd8\xff\xc0\x00\x11\x08" + height.to_bytes(2, "big") + width.to_bytes(2, "big") + b"\x00" * 8


def _fixture_html():
    player = {
        "videoDetails": {
            "title": "Teste 123?",
            "author": "Canal Sintético",
            "lengthSeconds": "120",
            "viewCount": "12345",
            "defaultAudioLanguage": "pt",
            "shortDescription": "Intro\n00:00 Abertura\n01:10 Prova\n",
            "thumbnail": {"thumbnails": [{"url": "https://img.invalid/thumb.jpg"}]},
        },
        "microformat": {"playerMicroformatRenderer": {"publishDate": "2026-12-01T00:00:00Z"}},
        "captions": {"playerCaptionsTracklistRenderer": {"captionTracks": [
            {"languageCode": "pt", "kind": "asr", "baseUrl": "https://timedtext.invalid/api?x=1"},
        ]}},
        "storyboards": {},
    }
    data = {"responseContext": {}, "contents": {}}
    return (
        "<script>var ytInitialPlayerResponse = " + json.dumps(player) + ";</script>"
        "<script>var ytInitialData = " + json.dumps(data) + ";</script>"
    )


class FakeFetcher:
    def __call__(self, url):
        if "youtube.com/watch" in url:
            return FetchResult(200, "text/html", _fixture_html().encode())
        if "timedtext.invalid" in url:
            return FetchResult(200, "text/html", b"")  # endpoint vazio nesta sessão
        if "img.invalid" in url:
            return FetchResult(200, "image/jpeg", _jpeg())
        if "oembed" in url:
            body = json.dumps({"author_url": "https://www.youtube.com/@synthetic"}).encode()
            return FetchResult(200, "application/json", body)
        raise AssertionError(url)


class TestNormalizeAndParse(unittest.TestCase):
    def test_normalize_variants(self):
        self.assertEqual(normalize_video_id("BZ91HEqkr40"), "BZ91HEqkr40")
        self.assertEqual(normalize_video_id("https://youtu.be/BZ91HEqkr40?t=9"), "BZ91HEqkr40")
        self.assertEqual(normalize_video_id("https://www.youtube.com/watch?v=BZ91HEqkr40&list=x"), "BZ91HEqkr40")
        self.assertEqual(normalize_video_id("https://www.youtube.com/shorts/BZ91HEqkr40"), "BZ91HEqkr40")
        with self.assertRaises(ValueError):
            normalize_video_id("https://example.invalid/nope")

    def test_description_signals(self):
        signals = description_signals("Inscreva-se no canal! Patrocinado por X. Link afiliado: https://example.invalid/a")
        self.assertEqual(signals["cta_subscribe_term"], "inscreva")
        self.assertEqual(signals["sponsorship_terms"], ["patrocin"])
        self.assertEqual(signals["affiliate_terms"], ["afiliad"])
        self.assertEqual(signals["external_link_count"], 1)
        self.assertFalse(description_signals("")["present"])

    def test_chapters_and_timedtext(self):
        self.assertEqual(parse_chapters("00:00 A\n01:10 B\ntexto"), [
            {"start_sec": 0, "label": "A"}, {"start_sec": 70, "label": "B"},
        ])
        body = json.dumps({"events": [
            {"tStartMs": 0, "dDurationMs": 1500, "segs": [{"utf8": "oi "}, {"utf8": "mundo"}]},
            {"tStartMs": 2000, "dDurationMs": 500},
        ]}).encode()
        cues = parse_timedtext_json3(body)
        self.assertEqual(cues, [{"start_sec": 0.0, "duration_sec": 1.5, "text": "oi mundo"}])


class TestCollectAndMerge(unittest.TestCase):
    def test_http_collect_marks_missing_honestly(self):
        dossier = collect_http("BZ91HEqkr40", fetcher=FakeFetcher())
        self.assertEqual(dossier["metadata"]["title_original"], "Teste 123?")
        self.assertEqual(dossier["metadata"]["view_count"], 12345)
        self.assertEqual(dossier["metadata"]["like_count"], "não obtido")
        self.assertEqual(dossier["packaging"]["thumbnail"]["dimensions"], [32, 16])
        self.assertEqual(dossier["transcript"]["status"], "não obtido")
        self.assertIn("vazio", dossier["transcript"]["reason"])
        self.assertEqual(dossier["comments"]["text_signals"], "não obtido")
        self.assertEqual(dossier["frames"]["status"], "não obtido")

    def test_browser_merge_fills_timestamps_and_counts(self):
        dossier = collect_http("BZ91HEqkr40", fetcher=FakeFetcher())
        browser = {
            "likes_count": 42,
            "comments_count": 7,
            "comments_loaded_rows": 20,
            "comments_readable_rows": 19,
            "transcript_rows": 3,
            "cue_first_sec": [0, 4],
            "cue_last_sec": [119],
            "cue_missing_timestamps": 0,
            "screenshots": [{"anchor_sec": 2, "observed_sec": 2.1, "file": "BZ91HEqkr40-2.jpg"}],
            "errors": [],
        }
        dossier = merge_browser(dossier, browser)
        dossier = finalize_dossier(dossier)
        self.assertEqual(dossier["metadata"]["like_count"], 42)
        self.assertEqual(dossier["transcript"]["status"], "observado")
        self.assertEqual(dossier["transcript"]["cue_count"], 3)
        self.assertEqual(dossier["comments"]["count"], 7)
        self.assertEqual(dossier["frames"]["status"], "observado")
        md = render_markdown(dossier)
        self.assertIn("Sinais textuais: não obtido", md)
        json.dumps(dossier)  # serializável

    def test_finalize_excerpts_limit(self):
        dossier = collect_http("BZ91HEqkr40", fetcher=FakeFetcher())
        dossier["transcript"]["_cues"] = [
            {"start_sec": 0.0, "duration_sec": 1.0, "text": "x" * 300},
            {"start_sec": 2.0, "duration_sec": 1.0, "text": "segundo"},
        ]
        dossier = finalize_dossier(dossier, include_excerpts=1)
        self.assertNotIn("_cues", dossier["transcript"])
        self.assertEqual(len(dossier["transcript"]["excerpts"]), 1)
        self.assertLessEqual(len(dossier["transcript"]["excerpts"][0]["text"]), 160)

    def test_cli_invalid_transcript_combos_fail_closed(self):
        for argv in (
            ["B4BRNscYn3Y", "--output-dir", "/tmp/gci019-x", "--transcript-source", "browser"],
            ["B4BRNscYn3Y", "--output-dir", "/tmp/gci019-x", "--transcript-only", "--no-browser"],
            ["B4BRNscYn3Y", "--output-dir", "/tmp/gci019-x", "--caption-language", "pt"],
        ):
            with self.subTest(argv=argv), self.assertRaises(SystemExit) as ctx:
                cli_main(argv)
            self.assertEqual(ctx.exception.code, 2)

    def test_cli_rejects_bad_id_without_network(self):
        self.assertEqual(cli_main(["https://example.invalid/nope", "--output-dir", "/tmp/gci012-test"]), 2)


if __name__ == "__main__":
    unittest.main()
