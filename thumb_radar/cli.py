"""CLI stdlib: python -m thumb_radar --input videos.json --output-dir DIR"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .core import build_report, contact_sheet_html


def load_entries(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        for key in ("videos", "snapshots", "entries"):
            if isinstance(data.get(key), list):
                return data[key]
        raise ValueError("objeto JSON sem lista em videos/snapshots/entries")
    if isinstance(data, list):
        return data
    raise ValueError("entrada deve ser lista JSON ou objeto com lista")


def build_parser():
    p = argparse.ArgumentParser(
        prog="thumb_radar",
        description="Contact-sheet HTML de thumbs do segmento a partir de snapshots (sem rede).")
    p.add_argument("--input", required=True, help="JSON: lista ou {'videos': [...]}")
    p.add_argument("--output-dir", required=True)
    p.add_argument("--limit", type=int, default=30)
    p.add_argument("--title", default="Radar de thumbs — segmento")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        report = build_report(load_entries(args.input), limit=args.limit)
        # JSON estrito: allow_nan=False levanta se qualquer nao-finito escapar.
        report_text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
        page_text = contact_sheet_html(report, args.title)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"erro: {exc}")
        return 2
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page_text, encoding="utf-8")
    (out / "report.json").write_text(report_text + "\n", encoding="utf-8")
    print(f"validos={report['n_valid']} pulados={len(report['skipped'])} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
