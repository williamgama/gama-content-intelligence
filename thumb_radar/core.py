"""Motor minimo de thumbs performaticas do segmento — GCI-033 v1.

Entrada: snapshots JSON (lista ou {"videos": [...]}) com video_id, title,
views e, opcionais, channel_id, subscribers, duration_sec, age_days.
Saida: ranking + relatorio de padroes de titulo + contact-sheet HTML cujas
miniaturas sao servidas de i.ytimg.com (URL publica padrao do YouTube; esta
versao nao baixa imagens nem chama rede). Custo zero, stdlib apenas.

Views/inscritos e views/dia sao proxies descritivos por snapshot; sem
inscritos/idade, o campo fica null (nunca fallback numerico).
"""
from __future__ import annotations

import html
import re

_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_SUPERLATIVES = {
    "amazing", "incredible", "scary", "terrifying", "deadliest", "biggest",
    "incrivel", "inacreditavel", "assustador", "bizarro", "enorme",
    "increible", "aterrador", "enorme",
}


def thumb_url(video_id, quality="hqdefault"):
    """URL publica da miniatura; rejeita video_id fora do formato de 11 chars."""
    if not isinstance(video_id, str) or not _VIDEO_ID_RE.match(video_id):
        raise ValueError(f"video_id invalido: {video_id!r}")
    if quality not in ("default", "mqdefault", "hqdefault", "sddefault", "maxresdefault"):
        raise ValueError(f"quality invalida: {quality!r}")
    return f"https://i.ytimg.com/vi/{video_id}/{quality}.jpg"


def title_patterns(title):
    """Marcas superficiais do titulo (descritivas, nao causais)."""
    text = title or ""
    words = re.findall(r"[A-Za-zÀ-ÿ]+", text)
    return {
        "has_number": bool(re.search(r"\d", text)),
        "is_question": "?" in text,
        "has_caps_word": any(w.isupper() and len(w) >= 4 for w in words),
        "has_superlative": any(w.lower() in _SUPERLATIVES for w in words),
        "char_len": len(text),
    }


def _positive(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if value > 0 else None


def normalize_entry(raw):
    """Retorna (entry|None, reason|None). Sem rede, sem chute de valores."""
    if not isinstance(raw, dict):
        return None, "not_an_object"
    video_id = raw.get("video_id")
    if not isinstance(video_id, str) or not _VIDEO_ID_RE.match(video_id):
        return None, "invalid_video_id"
    views = _positive(raw.get("views"))
    if views is None:
        return None, "views_missing_or_zero"
    title = str(raw.get("title") or "")
    subscribers = _positive(raw.get("subscribers"))
    age_days = _positive(raw.get("age_days"))
    entry = {
        "video_id": video_id,
        "title": title,
        "channel_id": raw.get("channel_id"),
        "views": int(views),
        "subscribers": int(subscribers) if subscribers else None,
        "duration_sec": raw.get("duration_sec"),
        "age_days": age_days,
        "views_per_subscriber": (views / subscribers) if subscribers else None,
        "views_per_day": (views / age_days) if age_days else None,
        "thumb_url": thumb_url(video_id),
        "patterns": title_patterns(title),
    }
    return entry, None


def build_report(raw_entries, limit=30):
    entries, skipped = [], []
    seen = set()
    for idx, raw in enumerate(raw_entries):
        entry, reason = normalize_entry(raw)
        if entry is None:
            skipped.append({"index": idx, "reason": reason})
            continue
        if entry["video_id"] in seen:
            skipped.append({"index": idx, "reason": "duplicate_video_id"})
            continue
        seen.add(entry["video_id"])
        entries.append(entry)
    ranked = sorted(entries, key=lambda e: e["views"], reverse=True)[:limit]
    by_day = sorted((e for e in entries if e["views_per_day"] is not None),
                    key=lambda e: e["views_per_day"], reverse=True)[:limit]
    pattern_counts = {}
    for e in entries:
        for key, val in e["patterns"].items():
            if val is True:
                pattern_counts[key] = pattern_counts.get(key, 0) + 1
    return {
        "n_valid": len(entries),
        "skipped": skipped,
        "pattern_counts": pattern_counts,
        "top_by_views": ranked,
        "top_by_views_per_day": by_day,
    }


def contact_sheet_html(report, sheet_title="Radar de thumbs — segmento"):
    def card(e):
        chips = "".join(
            f'<span class="chip">{html.escape(k)}</span>'
            for k, v in e["patterns"].items() if v is True)
        vps = (f"{e['views_per_subscriber']:.2f} views/insc" if e["views_per_subscriber"] else "views/insc: null")
        vpd = (f"{e['views_per_day']:,.0f}/dia" if e["views_per_day"] else "views/dia: null")
        return (
            '<figure class="card">'
            f'<img loading="lazy" src="{html.escape(e["thumb_url"])}" alt="">'
            f'<figcaption><strong>{html.escape(e["title"])}</strong><br>'
            f'{e["views"]:,} views · {html.escape(vpd)} · {html.escape(vps)}<br>{chips}'
            f'</figcaption></figure>')

    cards = "\n".join(card(e) for e in report["top_by_views"])
    return ("<!DOCTYPE html><html lang=\"pt-BR\"><head><meta charset=\"utf-8\">"
            f"<title>{html.escape(sheet_title)}</title><style>"
            "body{font-family:system-ui,sans-serif;margin:16px}"
            ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}"
            ".card img{width:100%;height:auto;border-radius:6px}"
            ".chip{display:inline-block;background:#eee;border-radius:8px;"
            "padding:1px 7px;margin:1px;font-size:11px}"
            "</style></head><body>"
            f"<h1>{html.escape(sheet_title)}</h1>"
            f'<p>{report["n_valid"]} validos · padroes: {html.escape(str(report["pattern_counts"]))}</p>'
            f'<div class="grid">{cards}</div></body></html>\n')
