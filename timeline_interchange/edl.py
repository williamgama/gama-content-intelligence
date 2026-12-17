"""EDL simplificado proprio (legivel), exportavel e reimportavel.

Nao e CMX360 completo: linhas de evento no estilo EDL classico mais
linhas ``* META <scene_id> {json}`` com os campos que o EDL puro nao
carrega (hash, ref completa, legenda, audio, fonte/licenca), o que
permite round-trip lossless dentro deste formato proprio.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .timeline import FORMAT, FORMAT_VERSION, validate_timeline

_EVENT_RE = re.compile(
    r"^(\d+)\s+(\S+)\s+V\s+C\s+"
    r"(\d{2}:\d{2}:\d{2}:\d{2})\s+(\d{2}:\d{2}:\d{2}:\d{2})\s+"
    r"(\d{2}:\d{2}:\d{2}:\d{2})\s+(\d{2}:\d{2}:\d{2}:\d{2})\s*$"
)
_META_RE = re.compile(r"^\*\s+META\s+(\S+)\s+(\{.*\})\s*$")


def seconds_to_timecode(seconds: float, fps: float) -> str:
    total_frames = int(round(float(seconds) * float(fps)))
    if total_frames < 0:
        raise ValueError("timecode negativo nao suportado")
    fps_i = int(round(float(fps)))
    frames = total_frames % fps_i
    total_seconds = total_frames // fps_i
    secs = total_seconds % 60
    total_minutes = total_seconds // 60
    mins = total_minutes % 60
    hours = total_minutes // 60
    return f"{hours:02d}:{mins:02d}:{secs:02d}:{frames:02d}"


def timecode_to_seconds(timecode: str, fps: float) -> float:
    parts = timecode.split(":")
    if len(parts) != 4:
        raise ValueError(f"timecode invalido: {timecode!r}")
    hours, mins, secs, frames = (int(p) for p in parts)
    return ((hours * 3600 + mins * 60 + secs) * float(fps) + frames) / float(fps)


def export_edl(timeline: dict) -> str:
    errors = validate_timeline(timeline)
    if errors:
        raise ValueError("timeline invalida para EDL: " + "; ".join(errors))
    fps = timeline["fps"]
    lines = [
        f"TITLE: {timeline['title']}",
        f"TIMELINE_ID: {timeline['timeline_id']}",
        f"CREATED_BY: {timeline.get('created_by', '')}",
        "FORMAT: gama-timeline-interchange-edl 1",
        f"FPS: {fps:g}" if isinstance(fps, float) else f"FPS: {fps}",
        "",
    ]
    for scene in timeline["scenes"]:
        basename = Path(scene["media"]["ref"]).name
        lines.append(
            f"{scene['index']:03d}  {basename:<24} V     C  "
            f"{seconds_to_timecode(scene['source_in'], fps)} "
            f"{seconds_to_timecode(scene['source_out'], fps)} "
            f"{seconds_to_timecode(scene['pts_in'], fps)} "
            f"{seconds_to_timecode(scene['pts_out'], fps)}"
        )
        meta = {
            "media_ref": scene["media"]["ref"],
            "media_sha256": scene["media"]["sha256"],
            "media_kind": scene["media"].get("kind"),
            "media_size_bytes": scene["media"].get("size_bytes"),
            "caption": scene.get("caption"),
            "audio": scene.get("audio"),
            "source": scene.get("source"),
            "notes": scene.get("notes", ""),
        }
        lines.append(f"* META {scene['id']} {json.dumps(meta, ensure_ascii=False, sort_keys=True)}")
    return "\n".join(lines) + "\n"


def parse_edl(text: str) -> dict:
    """Reconstrói a timeline a partir do EDL proprio.

    Sem linha META, a cena é reconstruída só do evento (ref = basename,
    sha vazio, legenda/audio ausentes, fonte desconhecida): perda
    documentada do EDL puro. Com META (emitido por export_edl), o
    round-trip é lossless exceto o checksum.
    """
    title = ""
    timeline_id = ""
    created_by = ""
    fps: float = 30
    events: list[dict] = []
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("TITLE:"):
            title = line.split(":", 1)[1].strip()
        elif line.startswith("TIMELINE_ID:"):
            timeline_id = line.split(":", 1)[1].strip()
        elif line.startswith("CREATED_BY:"):
            created_by = line.split(":", 1)[1].strip()
        elif line.startswith("FPS:"):
            value = line.split(":", 1)[1].strip()
            fps = float(value) if "." in value else int(value)
        elif (m := _META_RE.match(line)) is not None and events:
            # Exportador emite META logo apos o evento dono.
            events[-1]["scene_id_from_meta"] = m.group(1)
            events[-1]["meta"] = json.loads(m.group(2))
        elif (m := _EVENT_RE.match(line)) is not None:
            index, basename, src_in, src_out, rec_in, rec_out = m.groups()
            events.append(
                {
                    "index": int(index),
                    "basename": basename,
                    "source_in": timecode_to_seconds(src_in, fps),
                    "source_out": timecode_to_seconds(src_out, fps),
                    "pts_in": timecode_to_seconds(rec_in, fps),
                    "pts_out": timecode_to_seconds(rec_out, fps),
                    "scene_id_from_meta": None,
                    "meta": {},
                }
            )
    if not events:
        raise ValueError("EDL sem eventos validos")
    scenes = []
    for event in events:
        meta = event["meta"]
        scene_id = event["scene_id_from_meta"] or f"scene-{event['index']:03d}"
        if meta:
            media = {"ref": meta.get("media_ref") or event["basename"]}
            if meta.get("media_sha256"):
                media["sha256"] = meta["media_sha256"]
            else:
                media["sha256"] = ""
            if meta.get("media_kind") is not None:
                media["kind"] = meta["media_kind"]
            if meta.get("media_size_bytes") is not None:
                media["size_bytes"] = meta["media_size_bytes"]
            scenes.append(
                {
                    "id": scene_id,
                    "index": event["index"],
                    "pts_in": event["pts_in"],
                    "pts_out": event["pts_out"],
                    "source_in": event["source_in"],
                    "source_out": event["source_out"],
                    "media": media,
                    "caption": meta.get("caption"),
                    "audio": meta.get("audio"),
                    "source": meta.get("source"),
                    "notes": meta.get("notes", ""),
                }
            )
        else:
            scenes.append(
                {
                    "id": scene_id,
                    "index": event["index"],
                    "pts_in": event["pts_in"],
                    "pts_out": event["pts_out"],
                    "source_in": event["source_in"],
                    "source_out": event["source_out"],
                    "media": {"ref": event["basename"], "sha256": ""},
                    "caption": None,
                    "audio": None,
                    "source": {"name": "unknown-from-edl", "license": "unknown"},
                    "notes": "",
                }
            )
    result = {
        "format": FORMAT,
        "version": FORMAT_VERSION,
        "timeline_id": timeline_id,
        "title": title,
        "fps": fps,
        "scenes": scenes,
    }
    if created_by:
        result["created_by"] = created_by
    return result


def export_edl_to_file(timeline: dict, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(export_edl(timeline), encoding="utf-8")
    return target


def parse_edl_file(path: str | Path) -> dict:
    return parse_edl(Path(path).read_text(encoding="utf-8"))
