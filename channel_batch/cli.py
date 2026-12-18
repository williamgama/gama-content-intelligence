from __future__ import annotations

import argparse
import json
import sys

from .core import run_batch, run_transcript_batch


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Lote GCI-013: uploads recentes por canal -> dossiês + índice + resumo"
    )
    parser.add_argument("channels", nargs="+", help="Handles (@nome), nomes ou URLs de canal")
    parser.add_argument("--days", type=int, default=30, help="Janela de publicação em dias (padrão: 30)")
    parser.add_argument("--output-dir", required=True, help="Diretório de saída (progresso retomável)")
    parser.add_argument("--max-videos-per-channel", type=int, default=10)
    parser.add_argument("--browser-limit", type=int, default=3,
                        help="Máx. de vídeos enriquecidos no navegador nesta execução (padrão: 3)")
    parser.add_argument("--no-browser", action="store_true", help="Só HTTP público; sem painel/frames do navegador")
    parser.add_argument("--force", action="store_true", help="Reprocessar vídeos que já têm dossiê")
    parser.add_argument("--include-excerpts", type=int, default=0,
                        help="Excertos curtos de legenda por vídeo (padrão: 0 = nenhum)")
    parser.add_argument("--transcript-only-batch", action="store_true",
                        help="GCI-019: só .txt de transcrição dos aprovados no filtro título+descrição (browser captions-only)")
    parser.add_argument("--max-transcripts-per-channel", type=int, default=3,
                        help="Máx. de transcrições por canal neste modo (padrão: 3)")
    args = parser.parse_args(argv)
    if args.days <= 0 or args.max_videos_per_channel < 0 or args.browser_limit < 0 or args.max_transcripts_per_channel < 0:
        parser.error("--days deve ser > 0 e limites não podem ser negativos")
    if args.transcript_only_batch:
        if args.no_browser:
            parser.error("--no-browser contradiz --transcript-only-batch (requer browser captions-only)")
        receipt = run_transcript_batch(
            args.channels,
            args.output_dir,
            days=args.days,
            max_transcripts_per_channel=args.max_transcripts_per_channel,
            force=args.force,
        )
        print(json.dumps({
            "output_dir": args.output_dir,
            "days": args.days,
            "mode": "transcript-only-batch",
            "aggregate": receipt.get("aggregate"),
            "channels": [
                {
                    "slug": c.get("slug"),
                    "status": c.get("status"),
                    "discovered": c.get("discovered_count"),
                    "examined": c.get("examined_count"),
                    "transcribed": c.get("transcribed_count"),
                    "remaining_not_examined": c.get("remaining_not_examined"),
                    "reason": c.get("reason"),
                }
                for c in receipt.get("channels", [])
            ],
        }, ensure_ascii=False))
        return 0

    summary = run_batch(
        args.channels,
        args.output_dir,
        days=args.days,
        max_videos_per_channel=args.max_videos_per_channel,
        browser_limit=args.browser_limit,
        no_browser=args.no_browser,
        force=args.force,
        include_excerpts=args.include_excerpts,
    )
    print(json.dumps({
        "output_dir": args.output_dir,
        "days": args.days,
        "aggregate": summary.get("aggregate"),
        "channels": [
            {
                "slug": c.get("slug"),
                "status": c.get("status"),
                "discovered": c.get("discovered_count"),
                "written": c.get("eligible_written"),
                "reason": c.get("reason"),
            }
            for c in summary.get("channels", [])
        ],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
