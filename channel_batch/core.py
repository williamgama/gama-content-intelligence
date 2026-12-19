"""Lote por canal sobre o youtube_dossier (GCI-013).

Descobre uploads recentes na página pública de vídeos do canal, filtra
pela data exata de publicação, gera dossiê por vídeo (reusando
``youtube_dossier``) e um resumo comparativo rastreável. Sem login, sem
API paga/vidIQ e sem baixar vídeos. Progresso é gravado após cada vídeo
em ``progress.json``; dossiês existentes são retomados sem reprocessar
(salvo ``--force``). Campo não obtido permanece ``não obtido``.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlparse

from youtube_dossier.core import (
    NOT_OBTAINED,
    _json_after,
    collect_http,
    default_fetcher,
    finalize_dossier,
    merge_browser,
    now_utc,
    write_dossier,
)

SCHEMA_VERSION = "gci-013-channel-batch/1"
STOPWORDS = {
    "como", "para", "com", "uma", "dos", "das", "que", "the", "and", "with", "when",
    "what", "los", "las", "del", "una", "und", "der", "die", "das", "wie", "ein",
}
_THEME_TOKEN = re.compile(r"[A-Za-zÀ-ÿ]{4,}")


def resolve_channel_page(value: str) -> str:
    text = value.strip()
    if "://" in text or "youtube.com" in text:
        parsed = urlparse(text if "://" in text else f"https://{text}")
        parts = [p for p in parsed.path.split("/") if p]
        if parts and parts[0] == "watch":
            raise ValueError("URL de vídeo não é um canal; informe um handle ou a URL do canal")
        if not parts:
            raise ValueError(f"canal não reconhecido: {value!r}")
        base = f"https://www.youtube.com/{'/'.join(parts)}"
        if not base.rstrip("/").endswith("/videos"):
            base = base.rstrip("/") + "/videos"
        return base
    handle = text.lstrip("@")
    if not handle or "/" in handle or " " in handle:
        raise ValueError(f"handle de canal inválido: {value!r}")
    return f"https://www.youtube.com/@{quote(handle, safe='_-')}/videos"


def channel_slug(page_url: str) -> str:
    parsed = urlparse(page_url)
    parts = [unquote(p) for p in parsed.path.split("/") if p]
    raw = parts[0].lstrip("@") if parts else "canal"
    ascii_text = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug or "canal"


def _text_of(node) -> str | None:
    if isinstance(node, dict):
        if isinstance(node.get("content"), str):
            return node["content"]
        if isinstance(node.get("simpleText"), str):
            return node["simpleText"]
        runs = node.get("runs")
        if isinstance(runs, list):
            return "".join(r.get("text", "") for r in runs if isinstance(r, dict)) or None
    return None


def _walk(obj):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from _walk(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _walk(value)


def _last_thumbnail(renderer: dict) -> str | None:
    thumbs = ((renderer.get("thumbnail") or {}).get("thumbnails") or [])
    if thumbs and isinstance(thumbs[-1], dict):
        return thumbs[-1].get("url")
    return None


def parse_channel_page(html: str, page_url: str) -> list[dict]:
    data = _json_after(html, "ytInitialData")
    candidates: list[dict] = []
    seen: set[str] = set()

    def add(video_id, title, published_text, length_text, views_text, thumbnail_url):
        if not video_id or video_id in seen:
            return
        seen.add(video_id)
        candidates.append({
            "video_id": video_id,
            "title": title,
            "published_text": published_text,
            "length_text": length_text,
            "views_text": views_text,
            "thumbnail_url": thumbnail_url,
            "source_url": f"https://www.youtube.com/watch?v={video_id}",
            "position": len(candidates),
        })

    for node in _walk(data):
        if "videoRenderer" in node and isinstance(node["videoRenderer"], dict):
            v = node["videoRenderer"]
            add(
                v.get("videoId"),
                _text_of(v.get("title")),
                _text_of(v.get("publishedTimeText")),
                _text_of(v.get("lengthText")),
                _text_of(v.get("shortViewCountText")) or _text_of(v.get("viewCountText")),
                _last_thumbnail(v),
            )
        if "lockupViewModel" in node and isinstance(node["lockupViewModel"], dict):
            v = node["lockupViewModel"]
            meta = (v.get("metadata") or {}).get("lockupMetadataViewModel") or {}
            title = (meta.get("title") or {}).get("content") if isinstance(meta.get("title"), dict) else None
            parts: list[str] = []
            for row_node in _walk(meta):
                for part in row_node.get("metadataParts", []) if isinstance(row_node, dict) else []:
                    text = _text_of(part.get("text") if isinstance(part, dict) else None)
                    if text:
                        parts.append(text)
            published_text = next((p for p in parts if parse_relative_age_days(p) is not None), None)
            views_text = next((p for p in parts if p != published_text), None)
            add(v.get("contentId"), title, published_text, None, views_text, _last_thumbnail(v.get("contentImage", {})) if isinstance(v.get("contentImage"), dict) else None)
    return candidates


_UNIT_DAYS = {
    "second": 1 / 86400, "segundo": 1 / 86400, "sekunde": 1 / 86400, "sekunden": 1 / 86400,
    "minute": 1 / 1440, "minuto": 1 / 1440, "minuten": 1 / 1440,
    "hour": 1 / 24, "hora": 1 / 24, "stunden": 1 / 24, "stunde": 1 / 24,
    "day": 1, "dia": 1, "día": 1, "tag": 1, "tagen": 1,
    "week": 7, "semana": 7, "woche": 7, "wochen": 7,
    "month": 30, "mês": 30, "mes": 30, "monat": 30, "monaten": 30,
    "year": 365, "ano": 365, "año": 365, "jahr": 365, "jahren": 365,
}
_AGE_PATTERNS = [
    re.compile(r"(\d+)\s*(seconds?|minutes?|hours?|days?|weeks?|months?|years?)\s+ago"),
    re.compile(r"(?:há|ha)\s+(\d+)\s*(segundos?|minutos?|horas?|dias?|semanas?|meses|anos?)"),
    re.compile(r"hace\s+(\d+)\s*(segundos?|minutos?|horas?|d[ií]as?|semanas?|meses|anos?|años?)"),
    re.compile(r"vor\s+(\d+)\s*(sekunden?|minuten?|stunden?|tagen|tag|wochen|woche|monaten|monat|jahren|jahr)"),
]


def parse_relative_age_days(text: str | None) -> float | None:
    if not text:
        return None
    lowered = text.lower().replace("streamed", "").strip()
    for pattern in _AGE_PATTERNS:
        match = pattern.search(lowered)
        if match:
            amount, unit = int(match.group(1)), match.group(2)
            singular = unit.rstrip("s")
            factor = _UNIT_DAYS.get(unit) or _UNIT_DAYS.get(singular)
            if factor is not None:
                return amount * factor
    return None


def parse_iso_datetime(value) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _entry_from_dossier(dossier: dict, candidate: dict | None, status: str, reason=None, dossier_rel: str | None = None) -> dict:
    meta = dossier.get("metadata", {}) if isinstance(dossier, dict) else {}
    pack = dossier.get("packaging", {}) if isinstance(dossier, dict) else {}
    return {
        "video_id": dossier.get("video_id") or (candidate or {}).get("video_id"),
        "source_url": dossier.get("source_url") or (candidate or {}).get("source_url"),
        "title": meta.get("title_original") if meta.get("title_original") not in (None, NOT_OBTAINED) else (candidate or {}).get("title") or NOT_OBTAINED,
        "published_at": meta.get("published_at") or NOT_OBTAINED,
        "duration_sec": meta.get("duration_sec") if isinstance(meta.get("duration_sec"), int) else NOT_OBTAINED,
        "view_count": meta.get("view_count") if isinstance(meta.get("view_count"), int) else NOT_OBTAINED,
        "transcript_status": (dossier.get("transcript") or {}).get("status", NOT_OBTAINED),
        "comments_count": (dossier.get("comments") or {}).get("count", NOT_OBTAINED),
        "status": status,
        "reason": reason,
        "dossier": dossier_rel,
        "packaging_title": pack.get("title") if isinstance(pack, dict) else NOT_OBTAINED,
    }


def _load_progress(out_dir: Path) -> dict:
    path = out_dir / "progress.json"
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("channels", {})
                return data
        except Exception:
            pass
    return {"schema_version": SCHEMA_VERSION, "updated_at_utc": now_utc(), "channels": {}}


def _save_progress(out_dir: Path, progress: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    progress["updated_at_utc"] = now_utc()
    tmp = out_dir / "progress.json.tmp"
    tmp.write_text(json.dumps(progress, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(out_dir / "progress.json")


def _theme_terms(dossier: dict) -> list[str]:
    pack = dossier.get("packaging", {}) if isinstance(dossier.get("packaging"), dict) else {}
    texts = [pack.get("title") or ""]
    texts += [c.get("label", "") for c in (pack.get("chapters") or []) if isinstance(c, dict)]
    counts: Counter[str] = Counter()
    for text in texts:
        for token in _THEME_TOKEN.findall(text.lower()):
            if token not in STOPWORDS and len(token) >= 4:
                counts[token] += 1
    return [term for term, _ in counts.most_common(5)]


def build_summary(records: list[dict]) -> dict:
    """records: [{channel_slug, dossier}] — apenas sinais observados, com evidência."""
    videos = []
    for record in records:
        dossier = record["dossier"]
        pack = dossier.get("packaging", {}) if isinstance(dossier.get("packaging"), dict) else {}
        desc = dossier.get("description_signals", {}) if isinstance(dossier.get("description_signals"), dict) else {}
        chapters = pack.get("chapters") or []
        transcript = dossier.get("transcript", {}) if isinstance(dossier.get("transcript"), dict) else {}
        comments = dossier.get("comments", {}) if isinstance(dossier.get("comments"), dict) else {}
        title = pack.get("title") or (dossier.get("metadata") or {}).get("title_original") or NOT_OBTAINED
        videos.append({
            "video_id": dossier.get("video_id"),
            "channel_slug": record.get("channel_slug"),
            "title": title,
            "source_url": dossier.get("source_url"),
            "published_at": (dossier.get("metadata") or {}).get("published_at", NOT_OBTAINED),
            "signals": {
                "hooks": {
                    "title_has_question": pack.get("title_has_question", NOT_OBTAINED),
                    "title_has_number": pack.get("title_has_number", NOT_OBTAINED),
                    "how_to_pattern": bool(re.search(r"\b(how|como|cómo|wie)\b", str(title).lower())),
                    "evidence_field": "packaging.title",
                },
                "structure": {
                    "chapters_count": pack.get("chapters_count", NOT_OBTAINED),
                    "chapter_labels": [c.get("label") for c in chapters[:6] if isinstance(c, dict)],
                    "speech_cue_count": transcript.get("cue_count") if transcript.get("cue_count") is not None else NOT_OBTAINED,
                    "evidence_field": "packaging.chapters / transcript.cue_count",
                },
                "packaging": {
                    "title_length_chars": pack.get("title_length_chars", NOT_OBTAINED),
                    "thumbnail_status": (pack.get("thumbnail") or {}).get("status", NOT_OBTAINED),
                    "thumbnail_dimensions": (pack.get("thumbnail") or {}).get("dimensions", NOT_OBTAINED),
                },
                "themes": {"terms": _theme_terms(dossier), "evidence_field": "packaging.title + chapters"},
                "cta_sponsorship": {
                    "cta_subscribe_term": desc.get("cta_subscribe_term"),
                    "sponsorship_terms": desc.get("sponsorship_terms", []),
                    "affiliate_terms": desc.get("affiliate_terms", []),
                    "external_link_count": desc.get("external_link_count", NOT_OBTAINED),
                    "evidence_field": "description_signals (descrição pública)",
                },
                "comments": {
                    "count": comments.get("count", NOT_OBTAINED),
                    "loaded_rows": comments.get("loaded_rows", NOT_OBTAINED),
                    "readable_rows": comments.get("readable_rows", NOT_OBTAINED),
                    "text_signals": comments.get("text_signals", NOT_OBTAINED),
                    "evidence_field": "comments.* (+ source_url do vídeo)",
                },
            },
        })
    total = len(videos)
    aggregate = {
        "videos_analyzed": total,
        "with_transcript_timestamps": sum(1 for v in videos if v["signals"]["structure"]["speech_cue_count"] not in (None, NOT_OBTAINED)),
        "with_question_title": sum(1 for v in videos if v["signals"]["hooks"]["title_has_question"] is True),
        "with_number_title": sum(1 for v in videos if v["signals"]["hooks"]["title_has_number"] is True),
        "with_cta_subscribe": sum(1 for v in videos if v["signals"]["cta_sponsorship"]["cta_subscribe_term"]),
        "with_sponsorship_terms": sum(1 for v in videos if v["signals"]["cta_sponsorship"]["sponsorship_terms"]),
        "comment_counts_observed": sum(1 for v in videos if isinstance(v["signals"]["comments"]["count"], int)),
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at_utc": now_utc(),
        "denominator_note": "agregados contam somente os dossiês analisados abaixo; não estimam o canal nem o mercado",
        "aggregate": aggregate,
        "videos": videos,
    }


def _truncation(max_videos_per_channel: int, examined_count: int, discovered_count: int) -> dict:
    remaining = max(0, discovered_count - examined_count)
    return {
        "max_videos_per_channel": max_videos_per_channel,
        "examined_count": examined_count,
        "discovered_count": discovered_count,
        "remaining_not_examined": remaining,
        "capped": remaining > 0,
    }


def _render_summary_md(summary: dict) -> str:
    agg = summary.get("aggregate", {})
    lines = [
        "# Resumo comparativo — GCI-013",
        "",
        f"- Gerado em: {summary.get('generated_at_utc')}",
        f"- Vídeos analisados: {agg.get('videos_analyzed')} (denominador dos agregados)",
        f"- Com timestamps: {agg.get('with_transcript_timestamps')}; título-pergunta: {agg.get('with_question_title')}; título-número: {agg.get('with_number_title')}",
        f"- CTA inscrever-se na descrição: {agg.get('with_cta_subscribe')}; termos de patrocínio: {agg.get('with_sponsorship_terms')}; contagens de comentários observadas: {agg.get('comment_counts_observed')}",
        "",
        "## Canais e truncamento",
        "",
        "| Canal | Estado | Descobertos | Examinados | Em janela (escritos/retomados) | Restantes não examinados | Teto atingido |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    for channel in summary.get("channels", []):
        trunc = channel.get("truncation") or {}
        lines.append(
            f"| {channel.get('slug')} | {channel.get('status')} | {channel.get('discovered_count')} "
            f"| {trunc.get('examined_count', channel.get('examined_count'))} | {channel.get('eligible_written')} "
            f"| {trunc.get('remaining_not_examined', channel.get('remaining_not_examined'))} | {trunc.get('capped')} |"
        )
    lines += [
        "",
        "| Vídeo | Canal | Título | Cues | Comentários | CTA/patrocínio |",
        "|---|---|---|---:|---|---|",
    ]
    for video in summary.get("videos", []):
        sig = video.get("signals", {})
        cta = sig.get("cta_sponsorship", {})
        cta_text = cta.get("cta_subscribe_term") or (";".join(cta.get("sponsorship_terms") or []) or NOT_OBTAINED)
        lines.append(
            f"| [{video.get('video_id')}]({video.get('source_url')}) | {video.get('channel_slug')} "
            f"| {str(video.get('title'))[:80]} | {sig.get('structure', {}).get('speech_cue_count')} "
            f"| {sig.get('comments', {}).get('count')} | {cta_text} |"
        )
    lines += ["", "Sinais são observações de título/capítulos/descrição/contadores; não são conclusões de retenção ou demanda.", ""]
    return "\n".join(lines)


def _render_index_md(index: dict) -> str:
    lines = [
        f"# Canal — {index.get('channel_input')}",
        "",
        f"- Página: {index.get('page_url')}",
        f"- Estado: {index.get('status')}",
        f"- Descobertos: {index.get('discovered_count')}; examinados: {index.get('examined_count')}; escritos/retomados em janela: {index.get('eligible_written')}",
        f"- Restantes não examinados (teto {index.get('max_videos_per_channel')} por canal): {index.get('remaining_not_examined')}",
        "",
        "| Vídeo | Título | Publicado | Views | Transcrição | Estado |",
        "|---|---|---|---:|---|---|",
    ]
    for entry in index.get("videos", []):
        lines.append(
            f"| [{entry.get('video_id')}]({entry.get('source_url')}) | {str(entry.get('title'))[:70]} "
            f"| {entry.get('published_at')} | {entry.get('view_count')} | {entry.get('transcript_status')} | {entry.get('status')} |"
        )
    if index.get("reason"):
        lines += ["", f"Motivo: {index['reason']}"]
    lines.append("")
    return "\n".join(lines)


def _default_browser(video_id: str, frames_dir: Path, duration_sec):
    from youtube_dossier.cli import _run_browser
    return _run_browser(video_id, frames_dir, duration_sec)


def run_batch(
    channels: list[str],
    output_dir: str | Path,
    days: int = 30,
    max_videos_per_channel: int = 10,
    browser_limit: int = 3,
    no_browser: bool = False,
    force: bool = False,
    include_excerpts: int = 0,
    fetch_channel_html=None,
    collect_video=None,
    run_browser_fn=None,
    now: datetime | None = None,
) -> dict:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    current = now or datetime.now(timezone.utc)
    window_start = current - timedelta(days=days)
    if fetch_channel_html is None:
        fetch_channel_html = lambda url: default_fetcher(url).body.decode("utf-8", "ignore")  # noqa: E731
    if collect_video is None:
        collect_video = collect_http
    if run_browser_fn is None:
        run_browser_fn = _default_browser
    browser_budget = 0 if no_browser else max(0, browser_limit)
    progress = _load_progress(out)
    channel_indexes: list[dict] = []
    summary_records: list[dict] = []

    for raw_channel in channels:
        try:
            page_url = resolve_channel_page(raw_channel)
        except ValueError as exc:
            slug = "canal-invalido"
            index = {"channel_input": raw_channel, "page_url": NOT_OBTAINED, "slug": slug,
                     "status": "inacessível", "reason": str(exc), "discovered_count": 0,
                     "eligible_written": 0, "examined_count": 0, "remaining_not_examined": 0,
                     "max_videos_per_channel": max_videos_per_channel,
                     "truncation": _truncation(max_videos_per_channel, 0, 0), "videos": []}
            channel_indexes.append(index)
            progress["channels"][slug] = {"status": "inacessível", "reason": str(exc), "videos": {}}
            _save_progress(out, progress)
            continue

        slug = channel_slug(page_url)
        channel_dir = out / slug
        channel_dir.mkdir(parents=True, exist_ok=True)
        progress["channels"].setdefault(slug, {"status": "pendente", "videos": {}})
        try:
            html = fetch_channel_html(page_url)
            candidates = parse_channel_page(html, page_url)
        except Exception as exc:
            reason = f"página do canal inacessível nesta sessão: {type(exc).__name__}"
            index = {"channel_input": raw_channel, "page_url": page_url, "slug": slug,
                     "status": "inacessível", "reason": reason, "discovered_count": 0,
                     "eligible_written": 0, "examined_count": 0, "remaining_not_examined": 0,
                     "max_videos_per_channel": max_videos_per_channel,
                     "truncation": _truncation(max_videos_per_channel, 0, 0), "videos": []}
            channel_indexes.append(index)
            progress["channels"][slug].update({"status": "inacessível", "reason": reason})
            _save_progress(out, progress)
            continue
        if not candidates:
            reason = "nenhum upload parseável na primeira carga da página pública de vídeos"
            index = {"channel_input": raw_channel, "page_url": page_url, "slug": slug,
                     "status": "inacessível", "reason": reason, "discovered_count": 0,
                     "eligible_written": 0, "examined_count": 0, "remaining_not_examined": 0,
                     "max_videos_per_channel": max_videos_per_channel,
                     "truncation": _truncation(max_videos_per_channel, 0, 0), "videos": []}
            channel_indexes.append(index)
            progress["channels"][slug].update({"status": "inacessível", "reason": reason})
            _save_progress(out, progress)
            continue

        entries: list[dict] = []
        eligible_written = 0
        for candidate in candidates:
            vid = candidate["video_id"]
            if eligible_written >= max_videos_per_channel:
                break
            rel_age = parse_relative_age_days(candidate.get("published_text"))
            if rel_age is not None and rel_age > days + 2:
                entry = _entry_from_dossier({}, candidate, "excluded_approx_age", reason=f"idade relativa ~{rel_age:g}d fora da janela de {days}d")
                entries.append(entry)
                continue

            dossier_path = channel_dir / f"{vid}.json"
            if not force and dossier_path.is_file():
                try:
                    existing = json.loads(dossier_path.read_text(encoding="utf-8"))
                except Exception:
                    existing = None
                if existing is not None:
                    published = parse_iso_datetime((existing.get("metadata") or {}).get("published_at"))
                    if published is not None and not (window_start <= published <= current):
                        entry = _entry_from_dossier(existing, candidate, "excluded_outside_window")
                    else:
                        entry = _entry_from_dossier(existing, candidate, "exists_resumed", dossier_rel=f"{slug}/{vid}.json")
                        eligible_written += 1
                        summary_records.append({"channel_slug": slug, "dossier": existing})
                    entries.append(entry)
                    progress["channels"][slug]["videos"][vid] = {"status": entry["status"]}
                    _save_progress(out, progress)
                    continue

            try:
                dossier = collect_video(vid)
            except Exception as exc:
                entry = _entry_from_dossier({}, candidate, "error", reason=f"coleta do vídeo: {type(exc).__name__}")
                entries.append(entry)
                progress["channels"][slug]["videos"][vid] = {"status": "error", "reason": entry["reason"]}
                _save_progress(out, progress)
                continue

            published = parse_iso_datetime((dossier.get("metadata") or {}).get("published_at"))
            if published is None:
                entry = _entry_from_dossier(dossier, candidate, "excluded_date_unverified", reason="data de publicação não obtida; janela não verificável")
                entries.append(entry)
                progress["channels"][slug]["videos"][vid] = {"status": entry["status"]}
                _save_progress(out, progress)
                continue
            if not (window_start <= published <= current):
                entry = _entry_from_dossier(dossier, candidate, "excluded_outside_window", reason=f"publicado em {published.date()} fora da janela de {days}d")
                entries.append(entry)
                progress["channels"][slug]["videos"][vid] = {"status": entry["status"]}
                _save_progress(out, progress)
                continue

            if browser_budget > 0:
                browser_budget -= 1
                duration = (dossier.get("metadata") or {}).get("duration_sec")
                try:
                    browser = run_browser_fn(vid, channel_dir / "frames", duration if isinstance(duration, int) else 0)
                except Exception as exc:  # contrato padrão retorna errors; injected raising não aborta o lote
                    browser = {"errors": [f"coletor de navegador: {type(exc).__name__}"]}
                dossier = merge_browser(dossier, browser)
            dossier = finalize_dossier(dossier, include_excerpts=max(0, include_excerpts))
            write_dossier(dossier, channel_dir)
            eligible_written += 1
            entry = _entry_from_dossier(dossier, candidate, "written", dossier_rel=f"{slug}/{vid}.json")
            entries.append(entry)
            summary_records.append({"channel_slug": slug, "dossier": dossier})
            progress["channels"][slug]["videos"][vid] = {"status": "written", "dossier": f"{slug}/{vid}.json"}
            _save_progress(out, progress)

        index = {
            "channel_input": raw_channel,
            "page_url": page_url,
            "slug": slug,
            "status": "concluído",
            "reason": None,
            "discovered_count": len(candidates),
            "eligible_written": eligible_written,
            "examined_count": len(entries),
            "remaining_not_examined": max(0, len(candidates) - len(entries)),
            "max_videos_per_channel": max_videos_per_channel,
            "truncation": _truncation(max_videos_per_channel, len(entries), len(candidates)),
            "videos": entries,
            "generated_at_utc": now_utc(),
        }
        channel_indexes.append(index)
        (channel_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (channel_dir / "index.md").write_text(_render_index_md(index), encoding="utf-8")
        progress["channels"][slug].update({"status": "concluído", "page_url": page_url})
        _save_progress(out, progress)

    summary = build_summary(summary_records)
    summary["channels"] = channel_indexes
    summary["aggregate"]["channels_capped"] = sum(
        1 for c in channel_indexes if (c.get("truncation") or {}).get("capped")
    )
    summary["aggregate"]["remaining_not_examined_total"] = sum(
        int((c.get("truncation") or {}).get("remaining_not_examined") or 0) for c in channel_indexes
    )
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "summary.md").write_text(_render_summary_md(summary), encoding="utf-8")
    _save_progress(out, progress)
    return summary


# --- GCI-019: lote transcript-only (reusa descoberta acima; sem dossiê completo) ---

_AI_RE = re.compile(
    r"\b(ia|ias|gpt|chatgpt|claude|gemini|intelig[êe]ncia artificial|artificial intelligence|agentes? de ia)\b",
    re.I,
)
_TITLE_COMM_RE = re.compile(
    r"(dinheiro|ganh|vend|renda|fatur|lucr|client|neg[óo]cio|money|earn|sell|sales|revenue|autopilot|autom[áa]tico)",
    re.I,
)
_DESC_COMM_RE = re.compile(
    r"(vend|client|whatsapp|comiss[ãa]o|afiliad|loja|site|serviç|preç|R\$|\$|cobrar|assinatura|agend|atendiment|prospect|proposta)",
    re.I,
)


def classify_for_transcript(title: str | None, description: str | None) -> tuple[str, str]:
    """Filtro obrigatório título+descrição antes de transcrever (GCI-014/019)."""
    title_ai = bool(_AI_RE.search(title or ""))
    desc_ai = bool(_AI_RE.search(description or ""))
    title_comm = bool(_TITLE_COMM_RE.search(title or ""))
    desc_comm = bool(_DESC_COMM_RE.search(description or ""))
    if title_ai and desc_ai and title_comm and desc_comm:
        return "incluir", "título e descrição indicam IA aplicada a negócio com mecanismo concreto"
    if (title_ai and title_comm) or (desc_ai and desc_comm):
        return "condicional", "evidência comercial/IA incompleta entre título e descrição; não transcrever"
    return "excluir", "sem aplicação comercial de IA evidente em título+descrição"


def _fetch_watch_metadata(video_id: str, fetcher) -> dict:
    html = fetcher(f"https://www.youtube.com/watch?v={video_id}").body.decode("utf-8", "ignore")
    player = _json_after(html, "ytInitialPlayerResponse")
    details = (player.get("videoDetails") or {}) if isinstance(player, dict) else {}
    micro = ((player.get("microformat") or {}).get("playerMicroformatRenderer") or {}) if isinstance(player, dict) else {}
    duration = details.get("lengthSeconds")
    return {
        "title": details.get("title"),
        "description": details.get("shortDescription", "") or "",
        "published_at": micro.get("publishDate"),
        "duration_sec": int(duration) if str(duration).isdigit() else None,
    }


def _default_captions_browser(video_id: str, frames_dir: Path):
    from youtube_dossier.cli import _run_browser
    return _run_browser(video_id, frames_dir, 0, mode="captions-only") or {}


def _error_kind(exc: Exception) -> str:
    code = getattr(exc, "code", None)
    if code in (429, 500, 502, 503, 504) or isinstance(exc, (URLError, TimeoutError)):
        return "erro_recuperavel"
    return "erro_definitivo"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _valid_start(value) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value) and 0 <= value <= 360000
    except (OverflowError, ValueError, TypeError):
        return False


def _format_ts(seconds: float) -> str:
    total = int(seconds)
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


def run_transcript_batch(
    channels: list[str],
    output_dir: str | Path,
    days: int = 90,
    max_transcripts_per_channel: int = 3,
    force: bool = False,
    fetch_channel_html=None,
    fetch_metadata=None,
    run_browser_captions=None,
    now: datetime | None = None,
) -> dict:
    """Lote mínimo: descoberta -> filtro título/descrição -> captions-only do navegador.

    Saída por vídeo aprovado: somente ``<slug>/<video_id>.txt``. Estados em
    ``progress.json`` (checkpoint retomável) e consolidado em ``receipt.json``.
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    current = now or datetime.now(timezone.utc)
    window_start = current - timedelta(days=days)
    if fetch_channel_html is None:
        fetch_channel_html = lambda url: default_fetcher(url).body.decode("utf-8", "ignore")  # noqa: E731
    if fetch_metadata is None:
        fetch_metadata = lambda vid: _fetch_watch_metadata(vid, default_fetcher)  # noqa: E731
    if run_browser_captions is None:
        run_browser_captions = _default_captions_browser

    progress_path = out / "progress.json"
    progress: dict = {"schema_version": "gci-019-transcript-batch/1", "channels": {}}
    if progress_path.is_file():
        try:
            loaded = json.loads(progress_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and loaded.get("schema_version") == "gci-019-transcript-batch/1":
                progress = loaded
                progress.setdefault("channels", {})
        except Exception:
            pass

    def save_progress() -> None:
        progress["schema_version"] = "gci-019-transcript-batch/1"
        _save_progress(out, progress)

    receipt_channels: list[dict] = []
    totals = Counter()
    terminal = {"transcrito", "sem_transcricao", "excluido", "condicional", "erro_definitivo"}

    for raw_channel in channels:
        try:
            page_url = resolve_channel_page(raw_channel)
        except ValueError as exc:
            receipt_channels.append({
                "channel_input": raw_channel, "slug": "canal-invalido", "status": "inacessível",
                "reason": str(exc), "discovered_count": 0, "examined_count": 0,
                "remaining_not_examined": 0, "videos": [],
            })
            continue
        slug = channel_slug(page_url)
        channel_dir = out / slug
        channel_dir.mkdir(parents=True, exist_ok=True)
        prog_ch = progress["channels"].setdefault(slug, {"videos": {}})
        try:
            candidates = parse_channel_page(fetch_channel_html(page_url), page_url)
        except Exception as exc:
            kind = _error_kind(exc)
            receipt_channels.append({
                "channel_input": raw_channel, "page_url": page_url, "slug": slug,
                "status": "inacessível", "reason": f"{kind}: {type(exc).__name__}",
                "discovered_count": 0, "examined_count": 0, "remaining_not_examined": 0, "videos": [],
            })
            prog_ch.update({"status": "inacessível", "reason": type(exc).__name__})
            save_progress()
            continue
        if not candidates:
            receipt_channels.append({
                "channel_input": raw_channel, "page_url": page_url, "slug": slug,
                "status": "inacessível", "reason": "nenhum upload parseável na primeira carga da página pública",
                "discovered_count": 0, "examined_count": 0, "remaining_not_examined": 0, "videos": [],
            })
            prog_ch.update({"status": "inacessível"})
            save_progress()
            continue

        entries: list[dict] = []
        examined = 0
        transcribed = 0
        for candidate in candidates:
            vid = candidate["video_id"]
            if transcribed >= max_transcripts_per_channel:
                break
            prev = (prog_ch.get("videos") or {}).get(vid)
            if prev and not force and prev.get("status") in terminal:
                # Retomada só vale com a janela atual e, para transcrito, com o .txt íntegro.
                prev_published = parse_iso_datetime(prev.get("published_at"))
                if prev_published is not None and not (window_start <= prev_published <= current):
                    entry = {"video_id": vid, "source_url": candidate.get("source_url"),
                             "title": prev.get("title") or candidate.get("title"),
                             "published_at": prev.get("published_at"), "classification": "excluir",
                             "status": "excluido",
                             "reason": f"publicado em {(prev_published.date() if prev_published else 'data desconhecida')} fora da janela atual de {days}d",
                             "txt": None, "cues": None}
                    entries.append(entry)
                    examined += 1
                    totals["excluido"] += 1
                    # Não sobrescrever o checkpoint: a classificação anterior pode voltar
                    # a valer quando a janela for ampliada de novo (90 -> 1 -> 90 dias).
                    continue
                resume_ok = prev_published is not None
                if prev.get("status") == "transcrito":
                    txt_path = channel_dir / f"{vid}.txt"
                    resume_ok = resume_ok and txt_path.is_file() and txt_path.stat().st_size > 0
                    if resume_ok and prev.get("sha256"):
                        try:
                            resume_ok = _sha256_file(txt_path) == prev["sha256"]
                        except Exception:
                            resume_ok = False
                    elif resume_ok:
                        resume_ok = False  # checkpoint legado sem hash: reprocessa uma vez e grava o digest
                window_excluded_prev = prev.get("status") == "excluido" and "janela" in (prev.get("reason") or "")
                if resume_ok and not window_excluded_prev:
                    status = "exists_resumed" if prev.get("status") == "transcrito" else prev.get("status")
                    entries.append({
                        "video_id": vid, "source_url": candidate.get("source_url"),
                        "title": prev.get("title") or candidate.get("title"),
                        "published_at": prev.get("published_at"),
                        "classification": prev.get("classification"),
                        "status": status, "reason": prev.get("reason"),
                        "txt": prev.get("txt"), "cues": prev.get("cues"), "sha256": prev.get("sha256"),
                    })
                    examined += 1
                    if prev.get("status") == "transcrito":
                        transcribed += 1
                        totals["transcrito"] += 1
                    elif prev.get("status") in terminal:
                        totals[prev["status"]] += 1
                    continue
                # .txt ausente/íntegro inválido: cai para o processamento normal abaixo.
            rel_age = parse_relative_age_days(candidate.get("published_text"))
            if rel_age is not None and rel_age > days + 2:
                entry = {"video_id": vid, "source_url": candidate.get("source_url"), "title": candidate.get("title"),
                         "published_at": None, "classification": "excluir", "status": "excluido",
                         "reason": f"idade relativa ~{rel_age:g}d fora da janela de {days}d", "txt": None, "cues": None}
                entries.append(entry)
                examined += 1
                totals["excluido"] += 1
                prog_ch["videos"][vid] = {"status": "excluido", "classification": "excluir", "reason": entry["reason"], "title": entry["title"]}
                save_progress()
                continue
            try:
                meta = fetch_metadata(vid)
            except Exception as exc:
                status = _error_kind(exc)
                entry = {"video_id": vid, "source_url": candidate.get("source_url"), "title": candidate.get("title"),
                         "published_at": None, "classification": None, "status": status,
                         "reason": f"metadados: {type(exc).__name__}", "txt": None, "cues": None}
                entries.append(entry)
                examined += 1
                totals[status] += 1
                prog_ch["videos"][vid] = {"status": status, "reason": entry["reason"], "title": entry["title"]}
                save_progress()
                continue
            examined += 1
            published = parse_iso_datetime(meta.get("published_at"))
            base = {
                "video_id": vid, "source_url": candidate.get("source_url"),
                "title": meta.get("title") or candidate.get("title"),
                "published_at": meta.get("published_at"),
            }
            if published is None:
                entry = {**base, "classification": None, "status": "erro_definitivo",
                         "reason": "data de publicação não obtida", "txt": None, "cues": None}
            elif not (window_start <= published <= current):
                entry = {**base, "classification": "excluir", "status": "excluido",
                         "reason": f"publicado em {published.date()} fora da janela de {days}d", "txt": None, "cues": None}
            elif (meta.get("duration_sec") or 0) < 480:
                entry = {**base, "classification": "excluir", "status": "excluido",
                         "reason": "fora do formato longo (>=480s)", "txt": None, "cues": None}
            else:
                classification, reason = classify_for_transcript(meta.get("title"), meta.get("description"))
                if classification != "incluir":
                    entry = {**base, "classification": classification,
                             "status": "condicional" if classification == "condicional" else "excluido",
                             "reason": reason, "txt": None, "cues": None}
                else:
                    try:
                        bres = run_browser_captions(vid, channel_dir / "frames") or {}
                    except Exception as exc:
                        bres = {"errors": [f"coletor de navegador: {type(exc).__name__}"], "cues": []}
                    if not isinstance(bres, dict):
                        bres = {"errors": ["coletor retornou resultado inválido (não-dict)"], "cues": []}
                    raw_cues = bres.get("cues")
                    cues_invalid = not isinstance(raw_cues, list)
                    if cues_invalid:
                        raw_cues = []
                    cues = [
                        c for c in raw_cues
                        if isinstance(c, dict)
                        and _valid_start(c.get("start_sec"))
                        and str(c.get("text") or "").strip()
                    ]
                    if cues:
                        txt_rel = f"{slug}/{vid}.txt"
                        try:
                            content = "\n".join(f"[{_format_ts(c['start_sec'])}] {c['text']}" for c in cues) + "\n"
                            digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
                            tmp_txt = channel_dir / f"{vid}.txt.tmp"
                            tmp_txt.write_text(content, encoding="utf-8")
                            tmp_txt.replace(channel_dir / f"{vid}.txt")
                        except Exception as exc:
                            entry = {**base, "classification": "incluir", "status": "erro_recuperavel",
                                     "reason": f"gravar transcrição: {type(exc).__name__}", "txt": None, "cues": 0}
                        else:
                            entry = {**base, "classification": "incluir", "status": "transcrito",
                                     "reason": None, "txt": txt_rel, "cues": len(cues), "sha256": digest}
                            transcribed += 1
                    else:
                        errs = bres.get("errors") or []
                        if not isinstance(errs, list):
                            errs = [str(errs)]
                        # sem_transcricao só com evidência explícita da fonte (painel abriu
                        # sem erros, transcript_rows==0 e nenhum cue bruto); todo o resto
                        # (falha operacional, painel inconclusivo, cues inválidos) é recuperável.
                        explicit_absent = not errs and not cues_invalid and not raw_cues and bres.get("transcript_absent_confirmed") is True
                        if cues_invalid:
                            reason = "cues inválidos: formato inesperado (não-lista)"
                        elif errs:
                            reason = "; ".join(str(e) for e in errs)
                        elif raw_cues:
                            reason = "cues inválidos: nenhum item válido"
                        else:
                            reason = "painel de transcrição sem cues"
                        entry = {**base, "classification": "incluir",
                                 "status": "sem_transcricao" if explicit_absent else "erro_recuperavel",
                                 "reason": reason, "txt": None, "cues": 0}
            entries.append(entry)
            totals[entry["status"]] += 1
            prog_ch["videos"][vid] = {
                "status": entry["status"], "classification": entry.get("classification"),
                "reason": entry.get("reason"), "title": entry.get("title"),
                "published_at": entry.get("published_at"), "txt": entry.get("txt"), "cues": entry.get("cues"),
                "sha256": entry.get("sha256"),
            }
            save_progress()

        remaining = max(0, len(candidates) - examined)
        receipt_channels.append({
            "channel_input": raw_channel, "page_url": page_url, "slug": slug, "status": "concluído",
            "reason": None, "discovered_count": len(candidates), "examined_count": examined,
            "transcribed_count": transcribed, "remaining_not_examined": remaining,
            "truncation": {"max_transcripts_per_channel": max_transcripts_per_channel,
                           "capped": remaining > 0 and transcribed >= max_transcripts_per_channel},
            "videos": entries,
        })
        prog_ch.update({"status": "concluído", "page_url": page_url})
        save_progress()

    receipt = {
        "schema_version": "gci-019-transcript-batch/1",
        "generated_at_utc": now_utc(),
        "window": {"days": days, "start_utc": window_start.isoformat().replace("+00:00", "Z"),
                   "end_utc": current.isoformat().replace("+00:00", "Z")},
        "aggregate": {
            "transcrito": totals["transcrito"], "sem_transcricao": totals["sem_transcricao"],
            "condicional": totals["condicional"], "excluido": totals["excluido"],
            "erro_recuperavel": totals["erro_recuperavel"], "erro_definitivo": totals["erro_definitivo"],
            "remaining_not_examined_total": sum(c["remaining_not_examined"] for c in receipt_channels),
        },
        "channels": receipt_channels,
    }
    (out / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    save_progress()
    return receipt
