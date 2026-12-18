"""Testes GCI-011 frente B: fixture sintética temporária vs. analyzer stdlib.

Cada teste gera a fixture original determinística em diretório temporário
(TemporaryDirectory), roda o analyzer sobre ela e compara com o ground
truth conhecido. Nenhum binário entra no repositório e nenhuma mídia de
terceiros é usada.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from video_evidence import build_temporal_map, generate_fixture  # noqa: E402

TOLERANCE_SEC = 0.15  # 1,5 frames a 10 fps; declarada no analyzer e nos testes


class VideoEvidenceTestCase(unittest.TestCase):
    def analyze(self, tmp: str, **fixture_kwargs):
        gt = generate_fixture(tmp, **fixture_kwargs)
        result = build_temporal_map(
            gt.frames_dir, gt.wav_path, fps=gt.fps, ground_truth=gt.to_dict()
        )
        return gt, result


class TestFixtureAndCuts(VideoEvidenceTestCase):
    def test_ground_truth_structure(self):
        with tempfile.TemporaryDirectory() as tmp:
            gt, result = self.analyze(tmp)
            self.assertEqual(gt.cuts_sec, [1.0, 2.0])
            self.assertEqual(gt.duration_sec, 3.0)
            self.assertEqual(result["n_frames"], 30)
            self.assertEqual(len(list(Path(gt.frames_dir).glob("*.ppm"))), 30)
            self.assertTrue(Path(gt.wav_path).exists())
            # Fundos distintos por cena e objeto presente em todas as cenas.
            backgrounds = [s.background for s in gt.scenes]
            self.assertEqual(len(set(backgrounds)), 3)
            motions = [m["centroid_xy"] for m in result["motion"]]
            self.assertTrue(all(c is not None for c in motions))

    def test_deterministic_generation(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            gt_a, _ = self.analyze(a)
            gt_b, _ = self.analyze(b)

            def digest(gt):
                frames = sorted(Path(gt.frames_dir).glob("*.ppm"))
                return [p.read_bytes() for p in frames], Path(gt.wav_path).read_bytes()

            self.assertEqual(digest(gt_a), digest(gt_b))

    def test_cut_precision_recall_perfect(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, result = self.analyze(tmp)
            detected = [c["time_sec"] for c in result["cuts"]]
            self.assertEqual(detected, [1.0, 2.0])
            cuts = result["metrics"]["cuts"]
            self.assertEqual(cuts["tolerance_sec"], TOLERANCE_SEC)
            self.assertEqual(cuts["precision"], 1.0)
            self.assertEqual(cuts["recall"], 1.0)
            self.assertEqual(cuts["f1"], 1.0)
            self.assertEqual((cuts["true_positives"], cuts["false_positives"], cuts["false_negatives"]), (2, 0, 0))


class TestMotion(VideoEvidenceTestCase):
    def test_centroid_tracks_object_per_scene(self):
        with tempfile.TemporaryDirectory() as tmp:
            gt, result = self.analyze(tmp)
            fps = gt.fps
            for scene_i, scene in enumerate(gt.scenes):
                frames_in_scene = int(round((scene.end_sec - scene.start_sec) * fps))
                first = result["motion"][scene_i * frames_in_scene]
                last = result["motion"][scene_i * frames_in_scene + frames_in_scene - 1]
                exp_first = gt.object_center_at_frame(scene, 0, frames_in_scene)
                exp_last = gt.object_center_at_frame(scene, frames_in_scene - 1, frames_in_scene)
                for got, exp in ((first["centroid_xy"], exp_first), (last["centroid_xy"], exp_last)):
                    self.assertAlmostEqual(got[0], exp[0], delta=1.0)
                    self.assertAlmostEqual(got[1], exp[1], delta=1.0)
                # Deslocamento intra-cena positivo e direção conforme a cena.
                self.assertGreater(result["motion_summary"]["per_segment_mean_displacement_px"][str(scene_i)], 0.5)
            seg0 = [m["centroid_xy"][0] for m in result["motion"][:10]]
            self.assertTrue(all(b > a for a, b in zip(seg0, seg0[1:])))  # cena 1: -> em x
            seg1 = [m["centroid_xy"][1] for m in result["motion"][10:20]]
            self.assertTrue(all(b > a for a, b in zip(seg1, seg1[1:])))  # cena 2: v em y
            seg2 = result["motion"][20:30]
            self.assertGreater(seg2[-1]["centroid_xy"][0], seg2[0]["centroid_xy"][0])
            self.assertLess(seg2[-1]["centroid_xy"][1], seg2[0]["centroid_xy"][1])  # cena 3: diagonal

    def test_no_motion_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, result = self.analyze(tmp, with_motion=False)
            self.assertEqual(result["metrics"]["cuts"]["precision"], 1.0)
            self.assertEqual(result["metrics"]["cuts"]["recall"], 1.0)
            self.assertEqual(result["motion_summary"]["n_displacements"], 27)
            self.assertEqual(result["motion_summary"]["mean_displacement_px"], 0.0)
            self.assertEqual(result["motion_summary"]["max_displacement_px"], 0.0)
            self.assertTrue(all(m["displacement_px"] in (0.0, None) for m in result["motion"]))


class TestAudioAndSync(VideoEvidenceTestCase):
    def test_audio_classification_accuracy(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, result = self.analyze(tmp)
            windows = result["audio_windows"]
            self.assertEqual(len(windows), 30)
            self.assertEqual([w["label"] for w in windows[:10]], ["silence"] * 10)
            self.assertEqual([w["label"] for w in windows[10:20]], ["tone"] * 10)
            self.assertEqual([w["label"] for w in windows[20:]], ["noise"] * 10)
            self.assertEqual(result["metrics"]["audio"]["accuracy"], 1.0)
            self.assertEqual(result["metrics"]["audio"]["correct_windows"], 30)
            self.assertEqual(result["audio_boundaries_sec"], [1.0, 2.0])
            # RMS/ZCR coerentes com os limiares declarados.
            self.assertLess(windows[0]["rms"], 0.01)
            self.assertGreater(windows[15]["rms"], 0.1)
            self.assertLess(windows[15]["zero_crossing_rate"], 0.20)
            self.assertGreater(windows[25]["zero_crossing_rate"], 0.20)

    def test_sync_offset_zero_on_aligned_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, result = self.analyze(tmp)
            sync = result["sync"]
            self.assertEqual(sync["n_matched"], 2)
            self.assertEqual(sync["mean_offset_sec"], 0.0)
            self.assertEqual(sync["mean_abs_offset_sec"], 0.0)
            self.assertEqual(result["metrics"]["mean_abs_sync_offset_sec"], 0.0)
            self.assertEqual(result["metrics"]["coverage_video"], 1.0)
            self.assertEqual(result["metrics"]["coverage_audio"], 1.0)

    def test_no_audio_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            gt, result = self.analyze(tmp, with_audio=False)
            self.assertIsNone(gt.wav_path)
            self.assertEqual(result["audio_windows"], [])
            self.assertEqual(result["audio_boundaries_sec"], [])
            self.assertIsNone(result["metrics"]["audio"]["accuracy"])
            self.assertEqual(result["metrics"]["coverage_audio"], 0.0)
            self.assertEqual(result["sync"]["n_matched"], 0)
            self.assertIsNone(result["sync"]["mean_abs_offset_sec"])
            # Vídeo continua analisável e perfeito sem áudio.
            self.assertEqual(result["metrics"]["cuts"]["precision"], 1.0)
            self.assertEqual(result["metrics"]["cuts"]["recall"], 1.0)
            self.assertEqual(result["metrics"]["coverage_video"], 1.0)


class TestTemporalMap(VideoEvidenceTestCase):
    def test_map_is_json_serializable_with_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, result = self.analyze(tmp)
            encoded = json.dumps(result, ensure_ascii=False)
            decoded = json.loads(encoded)
            self.assertEqual(decoded["schema_version"], "gci-011-video-evidence/1")
            self.assertEqual(decoded["duration_sec"], 3.0)
            self.assertEqual(decoded["sample_rate"], 8000)
            self.assertEqual(decoded["thresholds"]["cut_mean_abs_diff"], 25.0)
            self.assertEqual(len(decoded["motion"]), 30)
            self.assertEqual(len(decoded["audio_windows"]), 30)


if __name__ == "__main__":
    unittest.main()
