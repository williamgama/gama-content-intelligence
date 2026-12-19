from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from .core import (
    NOT_OBTAINED,
    collect_http,
    collect_transcript_cues,
    finalize_dossier,
    merge_browser,
    normalize_video_id,
    write_dossier,
)


def _run_browser(video_id: str, frames_dir: Path, duration_sec, mode: str = "full") -> dict | None:
    node = shutil.which("node")
    if not node:
        return {"errors": ["Node.js não encontrado para o coletor de navegador"]}
    script = Path(__file__).with_name("browser.mjs")
    if mode != "captions-only":
        frames_dir.mkdir(parents=True, exist_ok=True)
    try:
        proc = subprocess.run(
            [node, str(script), video_id, str(frames_dir), str(duration_sec or 0), mode],
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )
    except Exception as exc:
        return {"errors": [f"falha ao executar coletor de navegador: {type(exc).__name__}"]}
    if proc.returncode != 0:
        return {"errors": [f"coletor de navegador saiu com código {proc.returncode}"]}
    try:
        lines = [line for line in proc.stdout.splitlines() if line.strip()]
        return json.loads(lines[-1]) if lines else {"errors": ["coletor de navegador sem saída JSON"]}
    except Exception:
        return {"errors": ["coletor de navegador retornou saída inválida"]}


def _frames_analysis(frames_dir: Path | None, fps: int | None = None) -> dict | None:
    if frames_dir is None:
        return None
    if not frames_dir.is_dir():
        return {"status": "não obtido", "reason": "diretório de frames não existe"}
    ppms = sorted(frames_dir.glob("*.ppm"))
    if not ppms:
        return {"status": "não obtido", "reason": "nenhum frame PPM no diretório informado"}
    if fps is None:
        return {"status": "observado", "ppm_frames": len(ppms), "motion": None,
                "reason": "fps não declarado; informe --frames-fps para mapa temporal"}
    try:
        from video_evidence import build_temporal_map  # reuso GCI-011/B
        temporal = build_temporal_map(frames_dir, None, fps=fps)
        return {
            "status": "observado",
            "ppm_frames": len(ppms),
            "fps": fps,
            "cuts": temporal.get("cuts"),
            "motion": temporal.get("motion_summary"),
            "metrics": temporal.get("metrics"),
        }
    except Exception as exc:
        return {"status": "não obtido", "reason": f"analyzer de vídeo: {type(exc).__name__}"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gera dossiê público mínimo a partir de uma URL/ID do YouTube")
    parser.add_argument("url_or_id", help="URL watch/shorts/live/youtu.be ou ID de 11 caracteres")
    parser.add_argument("--output-dir", required=True, help="Diretório de saída do dossiê (.json/.md) e dos frames do navegador")
    parser.add_argument("--no-browser", action="store_true", help="Não usar o navegador local; apenas HTTP público")
    parser.add_argument("--include-excerpts", type=int, default=0, help="Quantos excertos curtos de legenda incluir (0 = nenhum)")
    parser.add_argument("--frames-dir", help="Diretório opcional com frames PPM já capturados para análise de movimento")
    parser.add_argument("--frames-fps", type=int, help="FPS dos frames PPM de --frames-dir (necessário para mapa temporal)")
    parser.add_argument("--transcript-only", action="store_true",
                        help="Só transcrição temporizada (sem navegador/metadados extras/comentários/frames); grava <id>.txt")
    parser.add_argument("--caption-language", help="Idioma da faixa de legenda para --transcript-only (ex.: pt); sem isto, exige defaultAudioLanguage inequívoco")
    parser.add_argument("--transcript-source", choices=["http", "browser"], default=None,
                        help="Fonte em --transcript-only: http (timedtext) ou browser (painel, só captions); padrão em transcript-only: browser")
    args = parser.parse_args(argv)
    if args.transcript_source and not args.transcript_only:
        parser.error("--transcript-source requer --transcript-only")
    if args.caption_language and not args.transcript_only:
        parser.error("--caption-language requer --transcript-only")
    if args.transcript_only and (args.transcript_source or "browser") == "browser" and args.no_browser:
        parser.error("--no-browser contradiz --transcript-source browser")

    try:
        video_id = normalize_video_id(args.url_or_id)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if args.transcript_only:
        out_dir = Path(args.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        source = args.transcript_source or "browser"
        if source == "browser" and args.caption_language:
            print("aviso: --caption-language ignorado no modo browser; idioma não verificado (painel não expõe a faixa)", file=sys.stderr)
        if source == "browser":
            browser_result = _run_browser(video_id, out_dir / "frames", 0, mode="captions-only") or {}
            cues = browser_result.get("cues") or []
            result = {
                "status": "observado" if cues else NOT_OBTAINED,
                "language": NOT_OBTAINED,
                "cue_count": len(cues),
                "cues": cues,
                "reason": None if cues else "; ".join(browser_result.get("errors") or []) or "painel de transcrição sem cues nesta sessão",
            }
        else:
            result = collect_transcript_cues(video_id, language=args.caption_language)
        txt_path = None
        if result.get("cues"):
            def _ts(seconds: float) -> str:
                total = int(seconds)
                hours, rem = divmod(total, 3600)
                minutes, secs = divmod(rem, 60)
                return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"
            txt_path = out_dir / f"{video_id}.txt"
            txt_path.write_text(
                "\n".join(f"[{_ts(cue['start_sec'])}] {cue['text']}" for cue in result["cues"]) + "\n",
                encoding="utf-8",
            )
        print(json.dumps({
            "video_id": video_id,
            "transcript_status": result.get("status"),
            "cue_count": result.get("cue_count", 0),
            "language": result.get("language"),
            "txt": str(txt_path) if txt_path else None,
            "source": source,
            "timedtext": result.get("timedtext"),
            "reason": result.get("reason"),
        }, ensure_ascii=False))
        return 0 if result.get("cues") else 3

    out_dir = Path(args.output_dir)
    dossier = collect_http(video_id)

    browser_result = None
    if not args.no_browser:
        frames_dir = out_dir / "frames"
        duration = dossier.get("metadata", {}).get("duration_sec")
        browser_result = _run_browser(video_id, frames_dir, duration if isinstance(duration, int) else 0)
        dossier = merge_browser(dossier, browser_result)
        dossier.setdefault("sources", {})["browser"] = (
            "coletor local Node/Chrome headless" if browser_result and not browser_result.get("errors") else "não obtido"
        )

    frames_analysis = _frames_analysis(Path(args.frames_dir), args.frames_fps) if args.frames_dir else None
    dossier = finalize_dossier(dossier, include_excerpts=max(0, args.include_excerpts), frames_analysis=frames_analysis)
    json_path, md_path = write_dossier(dossier, out_dir)
    print(json.dumps({
        "video_id": video_id,
        "json": str(json_path),
        "markdown": str(md_path),
        "transcript_status": dossier.get("transcript", {}).get("status"),
        "comments_status": dossier.get("comments", {}).get("status"),
        "frames_status": dossier.get("frames", {}).get("status"),
        "browser_errors": (browser_result or {}).get("errors", []) if browser_result else [],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
