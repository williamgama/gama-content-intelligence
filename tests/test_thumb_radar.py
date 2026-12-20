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
