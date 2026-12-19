"""Dossiê mínimo a partir de uma URL/ID público do YouTube.

Coleta apenas superfícies públicas sem login (página do vídeo, oEmbed,
miniatura e, quando a faixa responder, legendas temporizadas). Campos que
não puderem ser obtidos neste ambiente são marcados como "não obtido" —
nada é inferido a partir de título, legenda alternativa ou contadores
antigos. Nenhuma transcrição integral ou texto de comentário é emitido
por padrão.
"""

from __future__ import annotations

import json
import re
import struct
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen

SCHEMA_VERSION = "gci-012-youtube-dossier/1"
NOT_OBTAINED = "não obtido"
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) GCI-012 dossier/1"


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def normalize_video_id(value: str) -> str:
    text = value.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", text):
        return text
    parsed = urlparse(text if "://" in text else f"https://{text}")
    host = parsed.netloc.lower()
    parts = [p for p in parsed.path.split("/") if p]
    candidates: list[str] = []
    if host in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        if parts and parts[0] == "watch":
            candidates = parse_qs(parsed.query).get("v", [])
        elif len(parts) >= 2 and parts[0] in {"shorts", "live", "embed"}:
            candidates = [parts[1]]
    elif host == "youtu.be" and parts:
        candidates = [parts[0]]
    for cand in candidates:
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", cand):
            return cand
    raise ValueError(f"não foi possível extrair um ID de vídeo de 11 caracteres de: {value!r}")


@dataclass
class FetchResult:
    status: int
    content_type: str
    body: bytes


def default_fetcher(url: str, timeout: float = 20.0) -> FetchResult:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"})
    with urlopen(req, timeout=timeout) as resp:  # noqa: S310 - URL pública construída pelo CLI
        return FetchResult(resp.status, resp.headers.get("Content-Type", ""), resp.read())


def _json_after(raw: str, marker: str) -> dict:
    idx = raw.find(marker)
    if idx < 0:
        return {}
    brace = raw.find("{", idx)
    if brace < 0:
        return {}
    try:
        obj, _ = json.JSONDecoder().raw_decode(raw[brace:])
    except json.JSONDecodeError:
        return {}
    return obj if isinstance(obj, dict) else {}


def _find_first(obj, key: str):
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for value in obj.values():
            found = _find_first(value, key)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = _find_first(value, key)
            if found is not None:
                return found
    return None


def _to_int(value) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    text = str(value).strip().replace(".", "").replace(",", "")
    return int(text) if re.fullmatch(r"\d+", text) else None


def parse_timestamp_label(label: str) -> int | None:
    match = re.fullmatch(r"(?:(\d+):)?(\d{1,2}):(\d{2})", label.strip())
    if not match:
        return None
    hours, minutes, seconds = (int(group) if group else 0 for group in match.groups())
    return hours * 3600 + minutes * 60 + seconds


CHAPTER_RE = re.compile(r"^\s*((?:\d{1,2}:)?\d{1,2}:\d{2})\b\s*[-–—.]?\s*(.*)$")

_CTA_TERMS = ("subscribe", "inscreva", "suscríbete", "suscribete", "abonniere", "abonnieren")
_SPONSOR_TERMS = ("sponsor", "patrocin", "auspici")
_AFFILIATE_TERMS = ("affiliate", "afiliad")


def description_signals(text: str) -> dict:
    """Sinais observáveis na descrição pública, sem armazenar o texto bruto."""
    lowered = (text or "").lower()
    links = set(re.findall(r"https?://[^\s\"'<>]+", text or ""))
    return {
        "present": bool((text or "").strip()),
        "cta_subscribe_term": next((t for t in _CTA_TERMS if t in lowered), None),
        "sponsorship_terms": [t for t in _SPONSOR_TERMS if t in lowered],
        "affiliate_terms": [t for t in _AFFILIATE_TERMS if t in lowered],
        "external_link_count": len(links),
    }


def parse_chapters(description: str) -> list[dict]:
    chapters = []
    for line in description.splitlines():
        match = CHAPTER_RE.match(line)
        if not match:
            continue
        sec = parse_timestamp_label(match.group(1))
        if sec is None:
            continue
        chapters.append({"start_sec": sec, "label": match.group(2).strip()[:100]})
    # mantém ordem e remove duplicatas exatas de tempo+rótulo
    seen, unique = set(), []
    for chapter in chapters:
        key = (chapter["start_sec"], chapter["label"])
        if key not in seen:
            seen.add(key)
            unique.append(chapter)
    return unique


def jpeg_size(body: bytes) -> list[int] | None:
    if len(body) < 4 or body[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(body):
        if body[i] != 0xFF:
            i += 1
            continue
        marker = body[i + 1]
        if marker in {0xC0, 0xC1, 0xC2}:
            height, width = struct.unpack(">HH", body[i + 5 : i + 9])
            return [width, height]
        if marker in {0xD8, 0x01} or 0xD0 <= marker <= 0xD9:
            i += 2
            continue
        if i + 4 > len(body):
            break
        length = struct.unpack(">H", body[i + 2 : i + 4])[0]
        if length < 2:
            break
        i += 2 + length
    return None


def choose_caption_track(tracks: list[dict], default_audio_language: str | None) -> dict | None:
    if not tracks:
        return None
    if default_audio_language:
        for track in tracks:
            if track.get("languageCode") == default_audio_language:
                return track
        primary = default_audio_language.split("-")[0]
        for track in tracks:
            if str(track.get("languageCode", "")).split("-")[0] == primary:
                return track
        return None
    return None


def parse_timedtext_json3(body: bytes) -> list[dict]:
    try:
        data = json.loads(body.decode("utf-8", "ignore"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return []
    cues = []
    for event in data.get("events", []):
        segs = event.get("segs") or []
        text = "".join(seg.get("utf8", "") for seg in segs).replace("\n", " ").strip()
        if not text:
            continue
        start_ms = event.get("tStartMs")
        if start_ms is None:
            continue
        cues.append({
            "start_sec": round(int(start_ms) / 1000, 3),
            "duration_sec": round(int(event.get("dDurationMs", 0)) / 1000, 3),
            "text": text,
        })
    return cues


def _timedtext_cues(chosen: dict, fetcher) -> tuple[list[dict], dict]:
    """Único caminho timedtext (fmt=json3 sem duplicar), com diagnóstico da resposta."""
    base = re.sub(r"([?&])fmt=[^&]*&", r"\1", chosen["baseUrl"])
    base = re.sub(r"&fmt=[^&]*$", "", base)
    url = base + ("&fmt=json3" if "?" in base else "?fmt=json3")
    resp = fetcher(url)
    diag = {
        "http_status": resp.status,
        "content_type": resp.content_type,
        "body_length": len(resp.body),
        "body_prefix": resp.body[:160].decode("utf-8", "ignore").replace("\n", " ")[:160],
    }
    return parse_timedtext_json3(resp.body), diag


def collect_transcript_cues(video_id: str, fetcher=default_fetcher, language: str | None = None) -> dict:
    """Transcript-only: página pública + timedtext, sem metadados extras/navegador.

    Reusa apenas fetcher/_json_after/choose_caption_track/parse_timedtext_json3.
    Não adivinha o idioma: sem ``defaultAudioLanguage`` inequívoco é preciso
    informar ``language`` (código da faixa, ex.: ``pt``)."""
    result: dict = {
        "video_id": video_id,
        "status": NOT_OBTAINED,
        "language": NOT_OBTAINED,
        "kind": NOT_OBTAINED,
        "cue_count": 0,
        "cues": [],
        "reason": None,
        "available_tracks": [],
    }
    try:
        html = fetcher(f"https://www.youtube.com/watch?v={video_id}").body.decode("utf-8", "ignore")
    except Exception as exc:
        result["reason"] = f"página pública: {type(exc).__name__}"
        return result
    player = _json_after(html, "ytInitialPlayerResponse")
    captions = (player.get("captions") or {}) if isinstance(player, dict) else {}
    tracks = (captions.get("playerCaptionsTracklistRenderer") or {}).get("captionTracks") or []
    result["available_tracks"] = [
        {"language": t.get("languageCode"), "kind": t.get("kind")}
        for t in tracks if isinstance(t, dict)
    ]
    chosen = None
    if language:
        primary = language.split("-")[0]
        chosen = next((t for t in tracks if t.get("languageCode") == language), None) or next(
            (t for t in tracks if str(t.get("languageCode", "")).split("-")[0] == primary), None
        )
        if chosen is None:
            result["reason"] = f"faixa '{language}' não anunciada; disponíveis: {result['available_tracks']}"
            return result
    else:
        chosen = choose_caption_track(tracks, (player.get("videoDetails") or {}).get("defaultAudioLanguage"))
    if not tracks:
        result["reason"] = "nenhuma faixa de legenda anunciada pela página"
        return result
    if chosen is None:
        result["reason"] = "faixa original ambígua sem defaultAudioLanguage; informe o idioma da faixa"
        return result
    if not chosen.get("baseUrl"):
        result["reason"] = "faixa escolhida sem baseUrl"
        return result
    try:
        cues, result["timedtext"] = _timedtext_cues(chosen, fetcher)
    except Exception as exc:
        result["reason"] = f"timedtext: {type(exc).__name__}"
        return result
    if not cues:
        result["reason"] = "endpoint de legendas retornou corpo vazio/não-parseável nesta sessão"
        return result
    result.update({
        "status": "observado",
        "language": chosen.get("languageCode"),
        "kind": chosen.get("kind"),
        "cue_count": len(cues),
        "cues": cues,
        "reason": None,
    })
    return result


def collect_http(video_id: str, fetcher=default_fetcher) -> dict:
    """Coleta metadados da página pública; nunca lança por campo ausente."""
    dossier: dict = {
        "schema_version": SCHEMA_VERSION,
        "video_id": video_id,
        "source_url": f"https://www.youtube.com/watch?v={video_id}",
        "generated_at_utc": now_utc(),
        "limitations": [],
    }
    errors: list[str] = []
    html = ""
    try:
        result = fetcher(dossier["source_url"])
        html = result.body.decode("utf-8", "ignore")
        dossier["_http"] = {"watch_status": result.status}
    except Exception as exc:  # URLError/HTTPError/timeout
        errors.append(f"página pública: {type(exc).__name__}")

    player = _json_after(html, "ytInitialPlayerResponse") if html else {}
    initial_data = _json_after(html, "ytInitialData") if html else {}
    details = player.get("videoDetails", {}) if isinstance(player, dict) else {}
    micro = player.get("microformat", {}).get("playerMicroformatRenderer", {}) if isinstance(player, dict) else {}

    # oEmbed como complemento (título/canal/miniatura) quando a página falhar
    # ou não expuser a URL do canal.
    oembed = {}
    try:
        from urllib.parse import quote
        res = fetcher(f"https://www.youtube.com/oembed?url={quote(dossier['source_url'], safe='')}&format=json")
        oembed = json.loads(res.body.decode("utf-8", "ignore"))
    except Exception as exc:
        errors.append(f"oEmbed: {type(exc).__name__}")

    thumbnails = (details.get("thumbnail") or {}).get("thumbnails") or []
    thumbnail_url = oembed.get("thumbnail_url") or (thumbnails[-1].get("url") if thumbnails else None)
    duration = _to_int(details.get("lengthSeconds"))
    chapters = parse_chapters(details.get("shortDescription", "") or "")
    caption_tracks_raw = (
        player.get("captions", {}).get("playerCaptionsTracklistRenderer", {}).get("captionTracks", [])
        if isinstance(player, dict) else []
    )
    caption_tracks = [
        {"language": t.get("languageCode"), "kind": t.get("kind")}
        for t in caption_tracks_raw if isinstance(t, dict)
    ]
    default_lang = details.get("defaultAudioLanguage")
    chosen = choose_caption_track(caption_tracks_raw, default_lang)

    comment_count = _to_int(_find_first(initial_data, "commentCount")) if initial_data else None

    thumbnail_info: dict = {"url": thumbnail_url, "status": NOT_OBTAINED}
    if thumbnail_url:
        try:
            res = fetcher(thumbnail_url)
            thumbnail_info = {
                "url": thumbnail_url,
                "status": "observado",
                "http_status": res.status,
                "content_type": res.content_type,
                "bytes": len(res.body),
                "dimensions": jpeg_size(res.body),
            }
        except Exception as exc:
            thumbnail_info = {"url": thumbnail_url, "status": NOT_OBTAINED, "reason": type(exc).__name__}

    transcript: dict = {
        "status": NOT_OBTAINED,
        "source": NOT_OBTAINED,
        "language": (chosen or {}).get("languageCode") if chosen else NOT_OBTAINED,
        "kind": (chosen or {}).get("kind") if chosen else NOT_OBTAINED,
        "available_tracks": caption_tracks,
        "cue_count": None,
        "first_cues_sec": [],
        "last_cues_sec": [],
        "missing_timestamps": None,
        "excerpts": [],
    }
    if chosen and chosen.get("baseUrl"):
        try:
            cues, _diag = _timedtext_cues(chosen, fetcher)
            if cues:
                transcript.update({
                    "status": "observado",
                    "source": "endpoint público de legendas temporizadas retornado pela página",
                    "cue_count": len(cues),
                    "first_cues_sec": [c["start_sec"] for c in cues[:5]],
                    "last_cues_sec": [c["start_sec"] for c in cues[-3:]],
                    "missing_timestamps": 0,
                    "_cues": cues,
                })
            else:
                transcript["reason"] = "endpoint de legendas retornou corpo vazio/não-parseável nesta sessão"
        except Exception as exc:
            transcript["reason"] = f"falha ao obter legendas temporizadas: {type(exc).__name__}"
    elif caption_tracks:
        transcript["reason"] = (
            "faixa original ambígua sem defaultAudioLanguage; "
            "o painel do player é a fonte comprovada (ver navegador, se usado)"
        )
    else:
        transcript["reason"] = "nenhuma faixa de legenda anunciada pela página"

    storyboard_present = bool(player.get("storyboards")) if isinstance(player, dict) else False

    dossier.update({
        "metadata": {
            "title_original": details.get("title") or oembed.get("title") or NOT_OBTAINED,
            "channel_name": details.get("author") or oembed.get("author_name") or NOT_OBTAINED,
            "channel_url": oembed.get("author_url") or NOT_OBTAINED,
            "published_at": micro.get("publishDate") or NOT_OBTAINED,
            "duration_sec": duration if duration is not None else NOT_OBTAINED,
            "view_count": _to_int(details.get("viewCount")) or NOT_OBTAINED,
            "like_count": NOT_OBTAINED,
        },
        "packaging": {
            "title": details.get("title") or oembed.get("title") or NOT_OBTAINED,
            "title_length_chars": len(details.get("title") or oembed.get("title") or "") or NOT_OBTAINED,
            "title_has_question": ("?" in (details.get("title") or oembed.get("title") or "") or "¿" in (details.get("title") or oembed.get("title") or "")) if (details.get("title") or oembed.get("title")) else NOT_OBTAINED,
            "title_has_number": bool(re.search(r"\d", details.get("title") or oembed.get("title") or "")) if (details.get("title") or oembed.get("title")) else NOT_OBTAINED,
            "thumbnail": thumbnail_info,
            "chapters_count": len(chapters),
            "chapters": chapters,
        },
        "transcript": transcript,
        "description_signals": description_signals(details.get("shortDescription", "") or ""),
        "comments": {
            "status": "observado" if comment_count is not None else NOT_OBTAINED,
            "count": comment_count if comment_count is not None else NOT_OBTAINED,
            "loaded_rows": NOT_OBTAINED,
            "readable_rows": NOT_OBTAINED,
            "text_signals": NOT_OBTAINED,
            "reason": None if comment_count is not None else "contagem não exposta nos dados iniciais da página; requer painel do player",
        },
        "frames": {
            "status": NOT_OBTAINED,
            "thumbnail_observed": thumbnail_info["status"] == "observado",
            "storyboard_spec_present": storyboard_present,
            "screenshots": [],
            "motion": NOT_OBTAINED,
            "reason": "amostra temporal requer reprodução no player/navegador ou frames fornecidos",
        },
        "narrative": {
            "chapters": chapters,
            "speech_cues": transcript["first_cues_sec"],
            "motion_status": NOT_OBTAINED,
            "audio_status": NOT_OBTAINED,
        },
        "collection_errors": errors,
    })
    return dossier


def merge_browser(dossier: dict, browser: dict | None) -> dict:
    if not browser:
        return dossier
    if browser.get("errors"):
        dossier.setdefault("limitations", []).append(
            "coletor de navegador: " + "; ".join(str(e)[:160] for e in browser["errors"][:3])
        )
    likes = browser.get("likes_count")
    if isinstance(likes, int):
        dossier["metadata"]["like_count"] = likes
    comments = dossier.get("comments", {})
    if browser.get("comments_count") is not None:
        comments.update({
            "status": "observado",
            "count": browser["comments_count"],
            "loaded_rows": browser.get("comments_loaded_rows", NOT_OBTAINED),
            "readable_rows": browser.get("comments_readable_rows", NOT_OBTAINED),
            "reason": None,
        })
    elif browser.get("comments_heading"):
        comments["heading"] = browser["comments_heading"]
    transcript = dossier.get("transcript", {})
    if browser.get("transcript_rows"):
        transcript.update({
            "status": "observado",
            "source": "painel público de transcrição no player (navegador local, sem login)",
            "language": transcript.get("language") if transcript.get("language") not in (None, NOT_OBTAINED) else NOT_OBTAINED,
            "kind": transcript.get("kind") if transcript.get("kind") not in (None, NOT_OBTAINED) else NOT_OBTAINED,
            "cue_count": browser["transcript_rows"],
            "first_cues_sec": browser.get("cue_first_sec", []),
            "last_cues_sec": browser.get("cue_last_sec", []),
            "missing_timestamps": browser.get("cue_missing_timestamps", NOT_OBTAINED),
            "reason": None,
        })
        dossier["narrative"]["speech_cues"] = browser.get("cue_first_sec", [])
    shots = browser.get("screenshots") or []
    if shots:
        dossier["frames"].update({
            "status": "observado",
            "screenshots": shots,
            "reason": None,
        })
    return dossier


def finalize_dossier(dossier: dict, include_excerpts: int = 0, frames_analysis: dict | None = None) -> dict:
    """Remove _cues do payload público; opcionalmente injeta excerpts curtos."""
    transcript = dossier.get("transcript", {})
    cues = transcript.pop("_cues", [])
    if include_excerpts > 0 and cues:
        transcript["excerpts"] = [
            {"start_sec": c["start_sec"], "duration_sec": c["duration_sec"], "text": c["text"][:160]}
            for c in cues[:include_excerpts]
        ]
    if frames_analysis is not None:
        dossier["frames"].update({
            "status": "observado",
            "analysis": frames_analysis,
            "motion": "observado" if frames_analysis.get("motion") else NOT_OBTAINED,
            "reason": None,
        })
        dossier["narrative"]["motion_status"] = dossier["frames"]["motion"]
    return dossier


def render_markdown(dossier: dict) -> str:
    meta = dossier.get("metadata", {})
    pack = dossier.get("packaging", {})
    thumb = pack.get("thumbnail", {}) if isinstance(pack, dict) else {}
    tr = dossier.get("transcript", {})
    com = dossier.get("comments", {})
    frames = dossier.get("frames", {})
    chapters = pack.get("chapters") or []
    lines = [
        f"# Dossiê YouTube — {dossier.get('video_id')}",
        "",
        f"- Gerado em: {dossier.get('generated_at_utc')}",
        f"- Fonte: {dossier.get('source_url')}",
        f"- Esquema: {dossier.get('schema_version')}",
        "",
        "## Metadados observados",
        "",
        f"- Título original: {meta.get('title_original')}",
        f"- Canal: {meta.get('channel_name')}",
        f"- Publicado: {meta.get('published_at')}",
        f"- Duração (s): {meta.get('duration_sec')}",
        f"- Views no snapshot: {meta.get('view_count')}",
        f"- Likes exibidos: {meta.get('like_count')}",
        "",
        "## Packaging",
        "",
        f"- Título: {pack.get('title')}",
        f"- Caracteres/pergunta/número: {pack.get('title_length_chars')} / {pack.get('title_has_question')} / {pack.get('title_has_number')}",
        f"- Miniatura: {thumb.get('status')} ({thumb.get('dimensions') or NOT_OBTAINED})",
        f"- Capítulos publicados: {pack.get('chapters_count')}",
    ]
    if chapters:
        lines += ["", "Primeiros capítulos: " + ", ".join(f"{c['start_sec']}s {c['label']}" for c in chapters[:6])]
    lines += [
        "",
        "## Transcrição com timestamps",
        "",
        f"- Estado: {tr.get('status')} — fonte: {tr.get('source')}",
        f"- Idioma/tipo: {tr.get('language')} / {tr.get('kind')}",
        f"- Segmentos: {tr.get('cue_count') if tr.get('cue_count') is not None else NOT_OBTAINED}",
        f"- Primeiros inícios (s): {tr.get('first_cues_sec') or NOT_OBTAINED}",
        f"- Últimos inícios (s): {tr.get('last_cues_sec') or NOT_OBTAINED}",
        "",
        "## Comentários",
        "",
        f"- Estado: {com.get('status')} — contagem: {com.get('count')}",
        f"- Linhas carregadas/legíveis: {com.get('loaded_rows')} / {com.get('readable_rows')}",
        f"- Sinais textuais: {com.get('text_signals')}",
        "",
        "## Frames, movimento e narrativa",
        "",
        f"- Amostra de frames: {frames.get('status')}",
        f"- Screenshots: {len(frames.get('screenshots') or [])}",
        f"- Motion: {frames.get('motion')}",
        f"- Áudio perceptual: {(dossier.get('narrative') or {}).get('audio_status')}",
        "",
        "## Limitações",
        "",
    ]
    limitations = dossier.get("limitations") or []
    if tr.get("reason"):
        limitations = [*limitations, f"Transcrição: {tr['reason']}"]
    if frames.get("reason"):
        limitations = [*limitations, f"Frames: {frames['reason']}"]
    if com.get("reason"):
        limitations = [*limitations, f"Comentários: {com['reason']}"]
    if dossier.get("collection_errors"):
        limitations = [*limitations, "Erros de coleta: " + "; ".join(dossier["collection_errors"])]
    if not limitations:
        limitations = ["Nenhuma limitação registrada nesta coleta."]
    lines += [f"- {item}" for item in limitations]
    lines.append("")
    return "\n".join(lines)


def write_dossier(dossier: dict, output_dir: str | Path) -> tuple[Path, Path]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    vid = dossier["video_id"]
    json_path = out / f"{vid}.json"
    md_path = out / f"{vid}.md"
    json_path.write_text(json.dumps(dossier, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(dossier), encoding="utf-8")
    return json_path, md_path
