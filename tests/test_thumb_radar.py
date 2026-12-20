# -*- coding: utf-8 -*-
"""GCI-033 — testes sinteticos do thumb_radar v1 (sem rede, sem dados reais)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from thumb_radar import build_report, contact_sheet_html, thumb_url  # noqa: E402


def entry(video_id, title, views, **kw):
    data = {"video_id": video_id, "title": title, "views": views,
            "channel_id": kw.pop("channel_id", "chanX")}
    data.update(kw)
    return data


class TestThumbRadar(unittest.TestCase):
    def test_thumb_url_and_reject_bad_id(self):
        self.assertEqual(thumb_url("abcdefghijk"),
                         "https://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg")
        with self.assertRaises(ValueError):
            thumb_url("../evil")
        with self.assertRaises(ValueError):
            thumb_url("curto")

    def test_patterns_and_metrics_null_without_denominators(self):
        rep = build_report([
            entry("abcdefghijk", "Novos Estudos Revelam um T-Rex Ainda Mais ASSUSTADOR?", 620087),
            entry("lmnopqrstuv", "Como sobreviveu 159 dias sozinho?", 1000,
                  subscribers=200, age_days=2),
        ])
        top = rep["top_by_views"][0]
        self.assertTrue(top["patterns"]["has_caps_word"])
        self.assertTrue(top["patterns"]["is_question"])
        self.assertIsNone(top["views_per_subscriber"])
        self.assertIsNone(top["views_per_day"])
        vip = rep["top_by_views_per_day"][0]
        self.assertEqual(vip["video_id"], "lmnopqrstuv")
        self.assertAlmostEqual(vip["views_per_subscriber"], 5.0)
        self.assertAlmostEqual(vip["views_per_day"], 500.0)
        self.assertEqual(rep["pattern_counts"].get("is_question"), 2)

    def test_invalid_and_duplicate_skipped_not_fatal(self):
        rep = build_report([
            entry("bad", "x", 10),
            entry("abcdefghijk", "ok", 0),
            entry("abcdefghijk", "valido", 10),
            entry("abcdefghijk", "duplicado", 20),
            "nao-objeto",
        ])
        reasons = [s["reason"] for s in rep["skipped"]]
        self.assertEqual(rep["n_valid"], 1)
        self.assertIn("invalid_video_id", reasons)
        self.assertIn("views_missing_or_zero", reasons)
        self.assertIn("duplicate_video_id", reasons)
        self.assertIn("not_an_object", reasons)

    def test_html_escapes_title_and_embeds_thumb(self):
        rep = build_report([entry("abcdefghijk", '<script>"x"</script> & teste', 10)])
        page = contact_sheet_html(rep)
        self.assertIn("https://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("<script>\"x\"", page)

    def test_top_by_views_per_subscriber_with_limit_1(self):
        # OC7-1: lider por views/inscritos nao pode sumir com --limit 1.
        rep = build_report([
            entry("abcdefghijk", "gigante", 1000000, subscribers=500000),
            entry("lmnopqrstuv", "pequeno viral", 5000, subscribers=100),
        ], limit=1)
        self.assertEqual(rep["top_by_views"][0]["video_id"], "abcdefghijk")
        self.assertEqual(rep["top_by_views_per_subscriber"][0]["video_id"],
                         "lmnopqrstuv")
        self.assertAlmostEqual(
            rep["top_by_views_per_subscriber"][0]["views_per_subscriber"], 50.0)

    def test_non_finite_preserves_valid_and_strict_json(self):
        # OC7-2: inf em views pula o item; idade infinita vira null; JSON estrito.
        rep = build_report([
            entry("abcdefghijk", "infinito", float("inf")),
            entry("lmnopqrstuv", "valido", 100, age_days=float("inf"),
                  subscribers=float("nan")),
        ])
        self.assertEqual(rep["n_valid"], 1)
        self.assertEqual(rep["skipped"][0]["reason"], "non_finite_views")
        only = rep["top_by_views"][0]
        self.assertIsNone(only["age_days"])
        self.assertIsNone(only["views_per_day"])
        self.assertIsNone(only["views_per_subscriber"])
        text = json.dumps(rep, ensure_ascii=False, allow_nan=False)
        self.assertNotIn("Infinity", text)
        self.assertNotIn("NaN", text)

    def test_dates_derive_age_and_preserve_instants(self):
        # OC7-3: sem age_days, deriva das datas e preserva os instantes.
        rep = build_report([
            entry("abcdefghijk", "com datas", 1000,
                  published_at_utc="2026-12-01T00:00:00Z",
                  observed_at_utc="2026-12-03T00:00:00Z"),
        ])
        e = rep["top_by_views"][0]
        self.assertEqual(e["published_at_utc"], "2026-12-01T00:00:00Z")
        self.assertEqual(e["observed_at_utc"], "2026-12-03T00:00:00Z")
        self.assertEqual(e["age_source"], "derived_from_dates")
        self.assertAlmostEqual(e["age_days"], 2.0)
        self.assertAlmostEqual(e["views_per_day"], 500.0)
        self.assertIn("media desde a publicacao",
                      rep["metric_definitions"]["views_per_day"])
        self.assertIn("nao infere", rep["metric_definitions"]["views_per_subscriber"])

    def test_html_labelled_ordered_by_views(self):
        rep = build_report([entry("abcdefghijk", "x", 10)])
        self.assertIn("ordenado por views", contact_sheet_html(rep))

    def test_mixed_batch_isolation(self):
        # OC7: lote misto — nenhum item invalido aborta os validos; JSON estrito.
        rep = build_report([
            entry("abcdefghijk", "valido um", 100, subscribers=10, age_days=2),
            entry("lmnopqrstuv", "views gigante", 10 ** 400),
            entry("vwxyzABC012", "idade gigante", 50, age_days=10 ** 400),
            entry("12345678901", "data extrema", 75,
                  published_at_utc="9999-12-31T23:59:59-14:00",
                  observed_at_utc="9999-12-31T23:59:59-14:00"),
            entry("validoDois1", "valido dois", 200,
                  channel_id=float("inf")),
            entry("validoTres1", "valido tres", 300,
                  channel_id=10 ** 400),
        ])
        ids = [e["video_id"] for e in rep["top_by_views"]]
        self.assertIn("abcdefghijk", ids)
        self.assertIn("validoDois1", ids)
        self.assertIn("validoTres1", ids)
        self.assertNotIn("lmnopqrstuv", ids)
        reasons = [s["reason"] for s in rep["skipped"]]
        self.assertIn("non_finite_views", reasons)
        by_id = {e["video_id"]: e for e in rep["top_by_views"] + rep["top_by_views_per_day"]}
        self.assertIsNone(by_id["vwxyzABC012"]["age_days"])
        self.assertIsNone(by_id["validoDois1"]["channel_id"])
        self.assertIsNone(by_id["validoTres1"]["channel_id"])
        text = json.dumps(rep, ensure_ascii=False, allow_nan=False)
        self.assertNotIn("Infinity", text)
        self.assertNotIn("NaN", text)
        page = contact_sheet_html(rep)
        self.assertIn("valido um", page)

    def test_cli_mixed_batch_writes_both_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "videos.json"
            out = Path(tmp) / "out"
            payload = {"videos": [
                entry("abcdefghijk", "valido", 100),
                entry("lmnopqrstuv", "gigante", 10 ** 400),
                entry("vwxyzABC012", "canal inf", 50, channel_id=float("inf")),
            ]}
            src.write_text(json.dumps(payload), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-m", "thumb_radar", "--input", str(src),
                 "--output-dir", str(out)],
                cwd=REPO_ROOT, capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            text = (out / "report.json").read_text(encoding="utf-8")
            self.assertNotIn("Infinity", text)
            self.assertNotIn("NaN", text)
            report = json.loads(text)
            self.assertEqual(report["n_valid"], 2)
            self.assertTrue((out / "index.html").exists())

    def test_cli_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "videos.json"
            out = Path(tmp) / "out"
            src.write_text(json.dumps({"videos": [
                entry("abcdefghijk", "Titulo teste 42", 1234)]}), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-m", "thumb_radar", "--input", str(src),
                 "--output-dir", str(out)],
                cwd=REPO_ROOT, capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue((out / "index.html").exists())
            report = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["n_valid"], 1)


if __name__ == "__main__":
    unittest.main()
