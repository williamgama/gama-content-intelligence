"""CLI stdlib: python -m outlier_intelligence --input snaps.json --focal-video-id ID"""
from __future__ import annotations

import argparse
import json
import sys

from .core import (DEFAULT_TOLERANCES_DAYS, DEDUPE_POLICIES, SCOPES,
                   TARGET_AGES_DAYS, analyze_snapshots)


def load_snapshots(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict) and isinstance(data.get("snapshots"), list):
        return data["snapshots"]
    if isinstance(data, list):
        return data
    raise ValueError("entrada deve ser lista JSON ou objeto {'snapshots': [...]}")


def build_parser():
    p = argparse.ArgumentParser(
        prog="outlier_intelligence",
        description="Outlier por idade comparavel (D7/D30/D90) sobre snapshots publicos datados.")
    p.add_argument("--input", required=True, help="JSON: lista de snapshots ou {'snapshots': [...]}")
    p.add_argument("--focal-video-id", required=True)
    p.add_argument("--scope", choices=SCOPES, default="own_channel")
    p.add_argument("--target-age-days", type=int, choices=TARGET_AGES_DAYS, default=7)
    p.add_argument("--tolerance-days", type=float, default=None,
                   help="padrao por alvo: " + ", ".join(
                       f"D{k}=±{v:g}d" for k, v in sorted(DEFAULT_TOLERANCES_DAYS.items())))
    p.add_argument("--dedupe-policy", choices=DEDUPE_POLICIES, default="keep_first",
                   help="politica explicita de duplicatas (video+observed)")
    p.add_argument("--outlier-ratio-threshold", type=float, default=2.0)
    p.add_argument("--duration-ratio", type=float, default=2.0,
                   help="candidato compativel se duracao em [focal/ratio, focal*ratio]")
    p.add_argument("--views-per-subscriber-floor", type=float, default=1.0,
                   help="piso registrado de views/inscritos para classificar outlier (GCI-028)")
    p.add_argument("--views-per-subscriber-discovery", type=float, default=10.0,
                   help="limiar da banda discovery_strong de views/inscritos")
    p.add_argument("--output", default=None, help="arquivo JSON de saida (padrao: stdout)")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        snapshots = load_snapshots(args.input)
        result = analyze_snapshots(
            snapshots, args.focal_video_id, scope=args.scope,
            target_age_days=args.target_age_days,
            tolerance_days=args.tolerance_days,
            dedupe_policy=args.dedupe_policy,
            outlier_ratio_threshold=args.outlier_ratio_threshold,
            duration_ratio=args.duration_ratio,
            views_per_subscriber_floor=args.views_per_subscriber_floor,
            views_per_subscriber_discovery=args.views_per_subscriber_discovery)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
