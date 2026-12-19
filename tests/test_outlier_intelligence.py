# -*- coding: utf-8 -*-
"""GCI-011 frente A — testes com fixtures 100% SINTETICAS rotuladas.

Nenhum dado real, nenhum ID real de video/canal, nenhum valor de GCI-009.
Os valores abaixo existem apenas para exercitar dedupe, cohortes por idade,
minimos, velocidade observada vs. lifetime, missing/zero e controles.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from outlier_intelligence import analyze_snapshots  # noqa: E402

PUB = datetime(2026, 1, 1, tzinfo=timezone.utc)


def snap(video_id, age_days, views, channel="chanA", language="en",
         provenance="spoken_listening_confirmed", duration=1200,
         fmt="long", niche="science", **extra):
    observed = PUB + timedelta(days=age_days)
    data = {
        "video_id": video_id,
        "channel_id": channel,
        "published_at_utc": PUB.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "observed_at_utc": observed.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "duration_sec": duration,
        "language": language,
        "language_provenance": provenance,
        "views": views,
        "likes": extra.pop("likes", 50),
        "comments": extra.pop("comments", 5),
        "subscribers": extra.pop("subscribers", 1000),
        "format": fmt,
        "niche": niche,
    }
    data.update(extra)
    return data


def own_cohort(focal_views=250, comparable_views=None, focal_subscribers=100):
    # focal_subscribers=100: views/inscritos do focal = 2,5 (banda breaking_out,
    # acima do piso 1,0 do criterio registrado GCI-028) nos casos sinteticos existentes.
    if comparable_views is None:
        comparable_views = [100] * 10
    snaps = [snap("focal001", 7, focal_views, subscribers=focal_subscribers)]
    snaps += [snap(f"cand{i:02d}", 7, v)
              for i, v in enumerate(comparable_views, start=1)]
    return snaps


def reason_codes(result):
    return [r["code"] for r in result["reasons"]]


class TestDedupe(unittest.TestCase):
    def test_keep_first_explicit(self):
        snaps = own_cohort()
        snaps.append(snap("cand01", 7, 999999))  # duplicata exata video+observed
        res = analyze_snapshots(snaps, "focal001", dedupe_policy="keep_first")
        self.assertEqual(res["dedupe"]["policy"], "keep_first")
        self.assertEqual(res["dedupe"]["rejected_duplicate_count"], 1)
        grp = res["dedupe"]["duplicate_groups"][0]
        self.assertEqual(grp["video_id"], "cand01")
        self.assertEqual(grp["kept_original_index"], 1)
        self.assertEqual(grp["rejected_original_indices"], [11])
        kept_views = {s["video_id"]: s["views"] for s in res["cohort"]["baseline"]}
        self.assertEqual(kept_views["cand01"], 100)

    def test_keep_last_explicit(self):
        snaps = own_cohort()
        snaps.append(snap("cand01", 7, 200))
        res = analyze_snapshots(snaps, "focal001", dedupe_policy="keep_last")
        kept_views = {s["video_id"]: s["views"] for s in res["cohort"]["baseline"]}
        self.assertEqual(kept_views["cand01"], 200)
        self.assertEqual(res["dedupe"]["duplicate_groups"][0]["kept_original_index"], 11)

    def test_reject_duplicates_removes_group(self):
        snaps = own_cohort()
        snaps.append(snap("cand01", 7, 999))
        res = analyze_snapshots(snaps, "focal001", dedupe_policy="reject_duplicates")
        self.assertNotIn("cand01", res["cohort"]["baseline_video_ids"])
        self.assertEqual(res["cohort"]["n"], 9)
        self.assertEqual(res["classification"], "insufficient_data")
        self.assertIsNone(res["outlier_ratio"])


class TestCohortAndFocalExclusion(unittest.TestCase):
    def test_focal_excluded_from_baseline(self):
        snaps = own_cohort(focal_views=100000)
        snaps.append(snap("focal001", 7.5, 200000))  # outro snapshot do focal: tambem fora
        res = analyze_snapshots(snaps, "focal001")
        self.assertNotIn("focal001", res["cohort"]["baseline_video_ids"])
        self.assertEqual(res["cohort"]["median_views"], 100.0)
        self.assertEqual(res["cohort"]["n"], 10)

    def test_outlier_and_not_outlier(self):
        res = analyze_snapshots(own_cohort(focal_views=250), "focal001")
        self.assertEqual(res["classification"], "outlier")
        self.assertEqual(res["confidence"], "moderate")
        self.assertAlmostEqual(res["outlier_ratio"], 2.5)
        res2 = analyze_snapshots(own_cohort(focal_views=150), "focal001")
        self.assertEqual(res2["classification"], "not_outlier")
        self.assertAlmostEqual(res2["outlier_ratio"], 1.5)

    def test_age_tolerance_excludes(self):
        snaps = own_cohort()
        snaps.append(snap("old001", 20, 50000))  # fora de D7±1d
        res = analyze_snapshots(snaps, "focal001", target_age_days=7)
        self.assertNotIn("old001", res["cohort"]["baseline_video_ids"])
        self.assertEqual(res["cohort"]["excluded_by_reason"]["age_outside_cohort_tolerance"], 1)

    def test_language_and_provenance_filters(self):
        snaps = own_cohort()
        snaps.append(snap("span001", 7, 50000, language="es"))
        snaps.append(snap("nolang1", 7, 50000, provenance=None))
        snaps.append(snap("short001", 7, 50000, fmt="short"))
        res = analyze_snapshots(snaps, "focal001")
        self.assertEqual(res["cohort"]["excluded_by_reason"]["language_mismatch"], 1)
        self.assertEqual(
            res["cohort"]["excluded_by_reason"]["language_provenance_missing_or_weak"], 1)
        self.assertEqual(res["cohort"]["excluded_by_reason"]["format_mismatch_or_unknown"], 1)
        self.assertEqual(res["cohort"]["n"], 10)

    def test_observed_before_published_invalid(self):
        bad = snap("bad00001", 7, 100)
        bad["observed_at_utc"] = "2025-12-31T00:00:00Z"
        res = analyze_snapshots(own_cohort() + [bad], "focal001")
        self.assertEqual(res["invalid_snapshots"][0]["reasons"],
                         ["observed_before_published"])


class TestMinimums(unittest.TestCase):
    def test_own_channel_below_10_insufficient_no_ratio(self):
        res = analyze_snapshots(own_cohort(comparable_views=[100] * 9), "focal001")
        self.assertEqual(res["classification"], "insufficient_data")
        self.assertEqual(res["confidence"], "low")
        self.assertIsNone(res["outlier_ratio"])  # nunca fallback/multiplicador fabricado
        self.assertIn("insufficient_cohort", reason_codes(res))

    def test_peers_sufficient(self):
        snaps = [snap("focal001", 7, 250, channel="chanFocal", subscribers=100)]
        channels = ["pA", "pB", "pC", "pD", "pE"]
        for i in range(20):
            snaps.append(snap(f"peer{i:02d}", 7, 100, channel=channels[i % 5]))
        res = analyze_snapshots(snaps, "focal001", scope="peers")
        self.assertEqual(res["classification"], "outlier")
        self.assertEqual(res["cohort"]["distinct_channels"], 5)
        self.assertAlmostEqual(res["cohort"]["max_channel_share"], 0.20)
        self.assertAlmostEqual(res["outlier_ratio"], 2.5)

    def test_peers_concentration_over_25pct_insufficient(self):
        snaps = [snap("focal001", 7, 250, channel="chanFocal")]
        plan = (["bigChan"] * 6 + ["pA"] * 4 + ["pB"] * 4 + ["pC"] * 3 + ["pD"] * 3)
        for i, ch in enumerate(plan):
            snaps.append(snap(f"peer{i:02d}", 7, 100, channel=ch))
        res = analyze_snapshots(snaps, "focal001", scope="peers")
        self.assertEqual(res["classification"], "insufficient_data")
        self.assertIsNone(res["outlier_ratio"])
        details = " ".join(r["detail"] for r in res["reasons"])
        self.assertIn("cohort_max_channel_share=0.300", details)

    def test_peers_too_few_channels_insufficient(self):
        snaps = [snap("focal001", 7, 250, channel="chanFocal")]
        for i in range(20):
            snaps.append(snap(f"peer{i:02d}", 7, 100, channel=f"p{i % 4}"))
        res = analyze_snapshots(snaps, "focal001", scope="peers")
        self.assertEqual(res["classification"], "insufficient_data")
        self.assertIn("cohort_channels=4", " ".join(r["detail"] for r in res["reasons"]))


class TestLifetimeVsVelocity(unittest.TestCase):
    def test_lifetime_separate_from_observed_velocity(self):
        snaps = [snap("focal001", 5, 1000), snap("focal001", 7, 2200)]
        snaps += [snap(f"cand{i:02d}", 7, 100) for i in range(1, 11)]
        res = analyze_snapshots(snaps, "focal001")
        focal = res["focal"]
        self.assertAlmostEqual(focal["lifetime_avg_views_per_day"], 2200 / 7.0)
        self.assertEqual(len(focal["observed_velocities"]), 1)
        vel = focal["observed_velocities"][0]
        self.assertEqual(vel["status"], "ok")
        self.assertAlmostEqual(vel["velocity_per_hour"], 1200 / 48.0)
        # lifetime medio desde a publicacao nao e a velocidade da janela:
        self.assertNotAlmostEqual(focal["lifetime_avg_views_per_day"] / 24.0,
                                  vel["velocity_per_hour"])
        self.assertEqual(res["classification"], "outlier")  # razao usa views em D7, nao VPH

    def test_negative_delta_flagged_suspect(self):
        snaps = [snap("focal001", 5, 2000), snap("focal001", 7, 1000)]
        snaps += [snap(f"cand{i:02d}", 7, 100) for i in range(1, 11)]
        res = analyze_snapshots(snaps, "focal001")
        vel = res["focal"]["observed_velocities"][0]
        self.assertEqual(vel["status"], "suspect_negative_delta")
        self.assertIsNone(vel["velocity_per_hour"])


class TestMissingZeroAndControls(unittest.TestCase):
    def test_zero_views_becomes_null_never_fallback(self):
        snaps = own_cohort(focal_views=250)
        snaps[0]["views"] = 0
        snaps[0]["likes"] = 0
        res = analyze_snapshots(snaps, "focal001")
        self.assertIsNone(res["focal"]["snapshot"]["views"])
        self.assertIsNone(res["focal"]["diagnostics"]["likes_per_1000_views"])
        self.assertEqual(res["classification"], "insufficient_data")
        self.assertIsNone(res["outlier_ratio"])
        self.assertIn("focal_views_missing_or_zero", reason_codes(res))

    def test_missing_views_candidate_excluded(self):
        snaps = own_cohort()
        snaps.append(snap("zero001", 7, 0))
        res = analyze_snapshots(snaps, "focal001")
        self.assertEqual(res["cohort"]["excluded_by_reason"]["views_missing_or_zero"], 1)
        self.assertNotIn("zero001", res["cohort"]["baseline_video_ids"])

    def test_controls_p40_60_and_le_p25(self):
        views = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
        res = analyze_snapshots(own_cohort(focal_views=200, comparable_views=views),
                                "focal001")
        controls = res["controls"]
        self.assertIsNotNone(controls["median_p40_60"])
        self.assertTrue(40 <= controls["median_p40_60"]["percentile_rank"] <= 60)
        self.assertIsNotNone(controls["weak_le_p25"])
        self.assertLessEqual(controls["weak_le_p25"]["percentile_rank"], 25)
        # regra declarada: ancora 50 -> empate 45/55 resolvido por idade e video_id
        self.assertEqual(controls["median_p40_60"]["video_id"], "cand05")
        self.assertEqual(controls["weak_le_p25"]["video_id"], "cand03")
        self.assertEqual(res["cohort"]["median_views"], 55.0)
        self.assertEqual((res["cohort"]["q1_views"], res["cohort"]["q3_views"]), (32.5, 77.5))


class TestViewsPerSubscriberCriterion(unittest.TestCase):
    """GCI-028: views/inscritos como criterio registrado, com travas."""

    def test_discovery_strong_registered_outlier(self):
        snaps = [snap("focal001", 7, 50000, subscribers=1000)]
        snaps += [snap(f"cand{i:02d}", 7, 100) for i in range(1, 11)]
        res = analyze_snapshots(snaps, "focal001")
        crit = res["views_per_subscriber_criterion"]
        self.assertEqual(res["classification"], "outlier")
        self.assertAlmostEqual(res["views_per_subscriber"], 50.0)
        self.assertAlmostEqual(crit["value"], 50.0)
        self.assertEqual(crit["band"], "discovery_strong")
        self.assertTrue(crit["registered"])
        self.assertTrue(crit["applied"])
        self.assertFalse(crit["blocks_outlier"])
        self.assertTrue(crit["cohort_commensurable"])
        self.assertIn("views_per_subscriber_registered", reason_codes(res))
        self.assertIn("views_per_subscriber_discovery_strong", reason_codes(res))
        self.assertEqual(res["parameters"]["views_per_subscriber_floor"], 1.0)
        self.assertEqual(res["parameters"]["views_per_subscriber_discovery"], 10.0)

    def test_below_floor_blocks_median_outlier(self):
        # Razao vs mediana alta (2,5x) mas views << inscritos: dentro da base.
        snaps = [snap("focal001", 7, 250, subscribers=100000)]
        snaps += [snap(f"cand{i:02d}", 7, 100) for i in range(1, 11)]
        res = analyze_snapshots(snaps, "focal001")
        crit = res["views_per_subscriber_criterion"]
        self.assertAlmostEqual(res["outlier_ratio"], 2.5)
        self.assertEqual(res["classification"], "not_outlier")
        self.assertEqual(crit["band"], "within_subscriber_base")
        self.assertTrue(crit["blocks_outlier"])
        self.assertIn("views_per_subscriber_below_floor_blocks_outlier",
                      reason_codes(res))

    def test_missing_subscribers_unknown_not_registered(self):
        # OC7-1: sem denominador, applied=false; mediana vira diagnostico separado.
        snaps = own_cohort(focal_views=250)
        snaps[0]["subscribers"] = None
        res = analyze_snapshots(snaps, "focal001")
        crit = res["views_per_subscriber_criterion"]
        self.assertIsNone(res["views_per_subscriber"])
        self.assertEqual(crit["band"], "unknown")
        self.assertFalse(crit["registered"])
        self.assertFalse(crit["applied"])
        self.assertTrue(crit["blocks_classification"])
        self.assertIn("views_per_subscriber_not_computable", reason_codes(res))
        self.assertIn("views_per_subscriber_blocks_classification", reason_codes(res))
        self.assertEqual(res["classification"], "insufficient_data")
        self.assertEqual(res["confidence"], "low")
        self.assertEqual(res["median_ratio_diagnostic"], "outlier")
        self.assertAlmostEqual(res["outlier_ratio"], 2.5)

    def test_cohort_sparse_subscribers_lock_recorded(self):
        # OC7-2: subconjunto sem inscritos nao sustenta classificacao combinada.
        snaps = [snap("focal001", 7, 250, subscribers=100)]
        snaps += [snap(f"cand{i:02d}", 7, 100, subscribers=None)
                  for i in range(1, 11)]
        res = analyze_snapshots(snaps, "focal001")
        crit = res["views_per_subscriber_criterion"]
        self.assertEqual(crit["cohort_with_subscribers_n"], 0)
        self.assertFalse(crit["cohort_commensurable"])
        self.assertFalse(crit["applied"])
        self.assertIn("views_per_subscriber_cohort_sparse", reason_codes(res))
        self.assertIn("views_per_subscriber_blocks_classification", reason_codes(res))
        self.assertEqual(res["classification"], "insufficient_data")
        self.assertEqual(res["median_ratio_diagnostic"], "outlier")

    def test_peers_subscriber_subset_concentration_lock(self):
        # OC7-2 (caso concreto): 20/40 com inscritos, 3 canais, 40% num so.
        snaps = [snap("focal001", 7, 250, channel="chanFocal", subscribers=100)]
        plan = (["bigChan"] * 8 + ["pA"] * 6 + ["pB"] * 6
                + ["pC"] * 5 + ["pD"] * 5 + ["pE"] * 5 + ["pF"] * 5)
        for i, ch in enumerate(plan):
            subs = 1000 if i < 20 else None
            snaps.append(snap(f"peer{i:02d}", 7, 100, channel=ch, subscribers=subs))
        res = analyze_snapshots(snaps, "focal001", scope="peers")
        crit = res["views_per_subscriber_criterion"]
        self.assertEqual(crit["cohort_with_subscribers_n"], 20)
        self.assertEqual(crit["cohort_subscribers_channels"], 3)
        self.assertAlmostEqual(crit["cohort_subscribers_max_channel_share"], 0.4)
        self.assertFalse(crit["cohort_commensurable"])
        self.assertEqual(res["classification"], "insufficient_data")
        self.assertEqual(res["median_ratio_diagnostic"], "outlier")

    def test_nan_inf_thresholds_rejected_api(self):
        # OC7-3: NaN/infinito rejeitados em todos os limiares (API).
        snaps = own_cohort()
        for kw in ({"outlier_ratio_threshold": float("nan")},
                   {"outlier_ratio_threshold": float("inf")},
                   {"duration_ratio": float("nan")},
                   {"views_per_subscriber_floor": float("inf")},
                   {"views_per_subscriber_floor": float("nan")},
                   {"views_per_subscriber_discovery": float("inf")},
                   {"tolerance_days": float("nan")}):
            with self.assertRaises(ValueError):
                analyze_snapshots(snaps, "focal001", **kw)

    def test_below_floor_with_blocked_cohort_not_blocks_outlier(self):
        # OC7 re-QA: coorte bloqueada + abaixo do piso => blocks_outlier=false
        # (inerte) e blocks_classification=true; mediana so como diagnostico.
        snaps = [snap("focal001", 7, 250, subscribers=100000)]
        snaps += [snap(f"cand{i:02d}", 7, 100, subscribers=None)
                  for i in range(1, 11)]
        res = analyze_snapshots(snaps, "focal001")
        crit = res["views_per_subscriber_criterion"]
        self.assertEqual(crit["band"], "within_subscriber_base")
        self.assertFalse(crit["blocks_outlier"])
        self.assertTrue(crit["blocks_classification"])
        self.assertFalse(crit["applied"])
        self.assertEqual(res["classification"], "insufficient_data")
        self.assertEqual(res["median_ratio_diagnostic"], "outlier")
        self.assertNotIn("views_per_subscriber_below_floor_blocks_outlier",
                         reason_codes(res))

    def test_insufficient_cohort_criterion_not_applied(self):
        res = analyze_snapshots(own_cohort(comparable_views=[100] * 9), "focal001")
        crit = res["views_per_subscriber_criterion"]
        self.assertEqual(res["classification"], "insufficient_data")
        self.assertIsNone(res["outlier_ratio"])
        self.assertFalse(crit["applied"])

    def test_custom_floor_via_parameter(self):
        snaps = own_cohort(focal_views=250, focal_subscribers=100000)
        res = analyze_snapshots(snaps, "focal001", views_per_subscriber_floor=0.001)
        self.assertEqual(res["classification"], "outlier")
        self.assertEqual(res["parameters"]["views_per_subscriber_floor"], 0.001)
        self.assertEqual(res["views_per_subscriber_criterion"]["band"], "breaking_out")


class TestCLI(unittest.TestCase):
    def test_cli_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "snaps.json"
            src.write_text(json.dumps({"snapshots": own_cohort(focal_views=250)}),
                           encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-m", "outlier_intelligence",
                 "--input", str(src), "--focal-video-id", "focal001",
                 "--scope", "own_channel", "--target-age-days", "7",
                 "--dedupe-policy", "keep_first"],
                cwd=REPO_ROOT, capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            result = json.loads(proc.stdout)
            self.assertEqual(result["classification"], "outlier")
            self.assertEqual(result["schema_version"], "gci-outlier/1")
            self.assertTrue(result["reasons"])

    def test_cli_nan_floor_rejected(self):
        # OC7-3: NaN via CLI deve falhar (exit 2), nunca classificar.
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "snaps.json"
            src.write_text(json.dumps({"snapshots": own_cohort()}), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-m", "outlier_intelligence",
                 "--input", str(src), "--focal-video-id", "focal001",
                 "--views-per-subscriber-floor", "nan"],
                cwd=REPO_ROOT, capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("finito", proc.stderr)


class TestFocalScope(unittest.TestCase):
    def test_repertoire_not_in_published_tree(self):
        # OC7 re-QA: repertorio GCI-028 fora do PR focal de codigo (copia privada).
        self.assertFalse(
            (REPO_ROOT / "research" / "gci-028-outlier-repertoire.md").exists())


if __name__ == "__main__":
    unittest.main()
