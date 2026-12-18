"""Modelo, escrita/leitura, validacao, relink, diff e rollback de timelines.

Formato aberto proprio (JSON, versao 1). Apenas biblioteca padrao.
Refs de midia sao relativas a pasta do arquivo JSON da timeline e
acompanhadas de SHA-256, para relink apos mover/copiar a pasta de midia.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import plistlib
import re
from pathlib import Path

FORMAT = "gama-timeline-interchange"
FORMAT_VERSION = 1
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_LABEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

_SYNTHETIC_SOURCE = {
    "name": "synthetic-internal",
    "license": "CC0-1.0-sintetico-GCI-011",
    "origin": "gerado-em-sandbox",
}

_ASSETS = {
    "take-a.bin": b"GCI011 synthetic placeholder take A - not a real video\n",
    "take-b.bin": b"GCI011 synthetic placeholder take B - not a real video\n",
    "take-c.bin": b"GCI011 synthetic placeholder take C - not a real video\n",
    "narration-a.txt": b"narracao sintetica A\n",
    "narration-b.txt": b"narracao sintetica B\n",
    "narration-c.txt": b"narracao sintetica C\n",
}


def compute_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical_checksum(data: dict) -> str:
    payload = {k: v for k, v in data.items() if k != "checksum"}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _media_entry(base_dir: Path, ref: str, kind: str) -> dict:
    path = base_dir / ref
    return {
        "ref": ref,
        "sha256": compute_sha256(path),
        "kind": kind,
        "size_bytes": path.stat().st_size,
    }


def build_synthetic_timeline(base_dir: str | Path) -> dict:
    """Cria ativos sinteticos minimos em base_dir/media e monta a timeline."""
    base = Path(base_dir)
    media_dir = base / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    for name, content in _ASSETS.items():
        target = media_dir / name
        if not target.exists():
            target.write_bytes(content)

    def media(name: str) -> dict:
        return _media_entry(base, f"media/{name}", "video-placeholder-synthetic")

    def audio(name: str, text: str) -> dict:
        entry = _media_entry(base, f"media/{name}", "audio-placeholder-synthetic")
        entry["text"] = text
        return entry

    scenes = [
        {
            "id": "scene-001",
            "index": 1,
            "pts_in": 0.0,
            "pts_out": 2.5,
            "source_in": 0.0,
            "source_out": 2.5,
            "media": media("take-a.bin"),
            "caption": {"text": "Abertura sintetica", "pts_in": 0.0, "pts_out": 2.5},
            "audio": audio("narration-a.txt", "narracao sintetica A"),
            "source": dict(_SYNTHETIC_SOURCE),
            "notes": "cena sintetica 1",
        },
        {
            "id": "scene-002",
            "index": 2,
            "pts_in": 2.5,
            "pts_out": 4.5,
            "source_in": 1.0,
            "source_out": 3.0,
            "media": media("take-b.bin"),
            "caption": {"text": "Meio sintetico", "pts_in": 2.5, "pts_out": 4.5},
            "audio": audio("narration-b.txt", "narracao sintetica B"),
            "source": dict(_SYNTHETIC_SOURCE),
            "notes": "cena sintetica 2",
        },
        {
            "id": "scene-003",
            "index": 3,
            "pts_in": 4.5,
            "pts_out": 7.5,
            "source_in": 0.5,
            "source_out": 3.5,
            "media": media("take-a.bin"),
            "caption": {"text": "Encerramento sintetico", "pts_in": 4.5, "pts_out": 7.5},
            "audio": audio("narration-c.txt", "narracao sintetica C"),
            "source": dict(_SYNTHETIC_SOURCE),
            "notes": "reuso de take com outro trim",
        },
    ]
    return {
        "format": FORMAT,
        "version": FORMAT_VERSION,
        "timeline_id": "gci011-synthetic-001",
        "title": "GCI-011 synthetic timeline",
        "fps": 30,
        "created_by": "synthetic-test",
        "scenes": scenes,
    }


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _check_media_ref(entry, label: str, errors: list[str], media_root: Path | None) -> None:
    if not isinstance(entry, dict):
        errors.append(f"{label}: deve ser objeto")
        return
    ref = entry.get("ref")
    sha = entry.get("sha256")
    if not isinstance(ref, str) or not ref:
        errors.append(f"{label}.ref: obrigatorio")
    elif Path(ref).is_absolute():
        errors.append(f"{label}.ref: deve ser relativo a pasta da timeline")
    if not isinstance(sha, str) or not _SHA256_RE.match(sha):
        errors.append(f"{label}.sha256: deve ser hex minusculo de 64 chars")
    if media_root is not None and isinstance(ref, str) and ref and not Path(ref).is_absolute():
        path = media_root / ref
        if not path.is_file():
            errors.append(f"{label}.ref: arquivo nao encontrado: {ref}")
        else:
            if isinstance(sha, str) and compute_sha256(path) != sha:
                errors.append(f"{label}.sha256: hash nao confere para {ref}")
            size = entry.get("size_bytes")
            if size is not None and path.stat().st_size != size:
                errors.append(f"{label}.size_bytes: tamanho nao confere para {ref}")


def validate_timeline(data, media_root: str | Path | None = None) -> list[str]:
    """Valida estrutura (e midia/link/hash se media_root for dado). Retorna erros."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["timeline: deve ser objeto JSON"]
    if data.get("format") != FORMAT:
        errors.append(f"format: esperado {FORMAT!r}")
    if data.get("version") != FORMAT_VERSION:
        errors.append(f"version: esperado {FORMAT_VERSION}")
    if not isinstance(data.get("timeline_id"), str) or not data["timeline_id"]:
        errors.append("timeline_id: obrigatorio")
    if not isinstance(data.get("title"), str) or not data["title"]:
        errors.append("title: obrigatorio")
    fps = data.get("fps")
    if not _is_number(fps) or not fps > 0:
        errors.append("fps: deve ser numero > 0")
        fps = 30
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        errors.append("scenes: lista nao vazia obrigatoria")
        scenes = []
    root = Path(media_root) if media_root is not None else None
    seen_ids: set[str] = set()
    prev_pts_out = None
    tol = 1.0 / float(fps) + 1e-6
    for pos, scene in enumerate(scenes):
        label = f"scenes[{pos}]"
        if not isinstance(scene, dict):
            errors.append(f"{label}: deve ser objeto")
            continue
        sid = scene.get("id")
        if not isinstance(sid, str) or not sid:
            errors.append(f"{label}.id: obrigatorio")
        elif sid in seen_ids:
            errors.append(f"{label}.id: duplicado {sid}")
        else:
            seen_ids.add(sid)
        if scene.get("index") != pos + 1:
            errors.append(f"{label}.index: esperado {pos + 1}")
        pts_in, pts_out = scene.get("pts_in"), scene.get("pts_out")
        src_in, src_out = scene.get("source_in"), scene.get("source_out")
        for name, val in (("pts_in", pts_in), ("pts_out", pts_out), ("source_in", src_in), ("source_out", src_out)):
            if not _is_number(val):
                errors.append(f"{label}.{name}: deve ser numero")
        if _is_number(pts_in) and _is_number(pts_out):
            if not pts_in < pts_out:
                errors.append(f"{label}: pts_in deve ser < pts_out")
            if prev_pts_out is not None and abs(pts_in - prev_pts_out) > tol:
                errors.append(f"{label}: pts_in nao contiguo ao pts_out anterior")
            prev_pts_out = pts_out
        if _is_number(src_in) and _is_number(src_out):
            if not src_in < src_out:
                errors.append(f"{label}: source_in deve ser < source_out")
            if _is_number(pts_in) and _is_number(pts_out) and abs((pts_out - pts_in) - (src_out - src_in)) > tol:
                errors.append(f"{label}: duracao PTS difere da duracao da fonte")
        _check_media_ref(scene.get("media"), f"{label}.media", errors, root)
        caption = scene.get("caption")
        if caption is not None:
            if not isinstance(caption, dict):
                errors.append(f"{label}.caption: deve ser objeto ou null")
            else:
                if not isinstance(caption.get("text"), str) or not caption["text"]:
                    errors.append(f"{label}.caption.text: obrigatorio")
                ci, co = caption.get("pts_in"), caption.get("pts_out")
                if not (_is_number(ci) and _is_number(co) and _is_number(pts_in) and _is_number(pts_out)):
                    errors.append(f"{label}.caption: pts_in/pts_out numericos obrigatorios")
                elif not (pts_in - tol <= ci < co <= pts_out + tol):
                    errors.append(f"{label}.caption: fora do intervalo da cena")
        audio = scene.get("audio")
        if audio is not None:
            _check_media_ref(audio, f"{label}.audio", errors, root)
        source = scene.get("source")
        if not isinstance(source, dict):
            errors.append(f"{label}.source: objeto obrigatorio")
        else:
            for field in ("name", "license"):
                if not isinstance(source.get(field), str) or not source[field]:
                    errors.append(f"{label}.source.{field}: obrigatorio")
    checksum = data.get("checksum")
    if checksum is not None and checksum != _canonical_checksum(data):
        errors.append("checksum: nao confere com o conteudo")
    return errors


def _require_valid(data: dict, media_root: Path | None = None) -> None:
    errors = validate_timeline(data, media_root=media_root)
    if errors:
        raise ValueError("timeline invalida: " + "; ".join(errors))


def write_timeline(data: dict, path: str | Path) -> dict:
    """Valida, calcula checksum, escreve JSON e devolve copia com checksum."""
    out = copy.deepcopy(data)
    out.pop("checksum", None)
    _require_valid(out)
    out["checksum"] = _canonical_checksum(out)
    _require_valid(out)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(out, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def read_timeline(path: str | Path) -> dict:
    """Le JSON pós-edição/reimporta, validando estrutura e checksum se presente."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    _require_valid(data)
    return data


def resolve_media_sha256(ref: str, media_root: str | Path) -> str:
    root = Path(media_root)
    direct = root / ref
    if direct.is_file():
        return compute_sha256(direct)
    matches = sorted(root.rglob(Path(ref).name))
    if len(matches) == 1:
        return compute_sha256(matches[0])
    raise FileNotFoundError(f"midia nao encontrada em media_root: {ref} ({len(matches)} candidatos)")


def relink_timeline(timeline: dict, search_root: str | Path, timeline_dir: str | Path | None = None):
    """Procura midia por basename+hash em search_root e atualiza refs relativas.

    Retorna (nova_timeline_sem_checksum, relatorio). Nunca altera arquivos.
    """
    new = copy.deepcopy(timeline)
    new.pop("checksum", None)
    root = Path(search_root).absolute()
    tdir = Path(timeline_dir).absolute() if timeline_dir is not None else root
    by_basename: dict[str, list[Path]] = {}
    if root.is_dir():
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            by_basename.setdefault(path.name, []).append(path)
    hash_cache: dict[Path, str] = {}

    def sha_of(p: Path) -> str:
        if p not in hash_cache:
            hash_cache[p] = compute_sha256(p)
        return hash_cache[p]

    report: list[dict] = []
    for scene in new.get("scenes", []):
        sid = scene.get("id")
        for field in ("media", "audio"):
            entry = scene.get(field)
            if not isinstance(entry, dict):
                continue
            ref, sha = entry.get("ref"), entry.get("sha256")
            item = {"scene_id": sid, "field": field, "old_ref": ref, "new_ref": ref, "status": "missing"}
            if isinstance(ref, str) and ref:
                direct = tdir / ref
                if direct.is_file() and sha_of(direct.absolute()) == sha:
                    item["status"] = "already_ok"
                    report.append(item)
                    continue
                candidates = by_basename.get(Path(ref).name, [])
                found = next((c for c in candidates if sha_of(c) == sha), None)
                if found is not None:
                    new_ref = os.path.relpath(found, tdir).replace(os.sep, "/")
                    entry["ref"] = new_ref
                    item.update({"new_ref": new_ref, "status": "relinked"})
                elif candidates:
                    item["status"] = "hash_mismatch"
            report.append(item)
    return new, report


def _walk_diff(before, after, path: str, scene_id, out: list[dict]) -> None:
    if isinstance(before, dict) and isinstance(after, dict):
        for key in sorted(set(before) | set(after)):
            _walk_diff(before.get(key), after.get(key), f"{path}.{key}", scene_id, out)
        return
    if before != after:
        out.append({"path": path, "scene_id": scene_id, "before": before, "after": after})


def diff_timeline(old: dict, new: dict) -> list[dict]:
    """Diff estruturado campo a campo; cenas casadas por id."""
    changes: list[dict] = []
    for key in sorted((set(old) | set(new)) - {"scenes", "checksum"}):
        _walk_diff(old.get(key), new.get(key), key, None, changes)
    old_scenes = {s.get("id"): s for s in old.get("scenes", []) if isinstance(s, dict)}
    new_scenes = {s.get("id"): s for s in new.get("scenes", []) if isinstance(s, dict)}
    for sid in list(old_scenes) + [s for s in new_scenes if s not in old_scenes]:
        if sid not in old_scenes:
            changes.append({"path": f"scenes[{sid}]", "scene_id": sid, "before": None, "after": new_scenes[sid]})
        elif sid not in new_scenes:
            changes.append({"path": f"scenes[{sid}]", "scene_id": sid, "before": old_scenes[sid], "after": None})
        else:
            _walk_diff(old_scenes[sid], new_scenes[sid], f"scenes[{sid}]", sid, changes)
    return changes


def apply_correction(
    timeline: dict,
    scene_id: str,
    *,
    new_media_ref: str | None = None,
    new_media_sha256: str | None = None,
    new_audio_ref: str | None = None,
    new_audio_sha256: str | None = None,
    pts_in: float | None = None,
    pts_out: float | None = None,
    source_in: float | None = None,
    source_out: float | None = None,
    caption_text: str | None = None,
    media_root: str | Path | None = None,
) -> dict:
    """Aplica correcao sintetica/humana a uma cena. Retorna nova timeline."""
    new = copy.deepcopy(timeline)
    new.pop("checksum", None)
    scene = next((s for s in new.get("scenes", []) if s.get("id") == scene_id), None)
    if scene is None:
        raise KeyError(f"cena nao encontrada: {scene_id}")
    if new_media_ref is not None:
        scene["media"]["ref"] = new_media_ref
        if new_media_sha256 is not None:
            scene["media"]["sha256"] = new_media_sha256
        elif media_root is not None:
            scene["media"]["sha256"] = resolve_media_sha256(new_media_ref, media_root)
        else:
            raise ValueError("new_media_ref exige new_media_sha256 ou media_root")
    if new_audio_ref is not None:
        if not isinstance(scene.get("audio"), dict):
            scene["audio"] = {}
        scene["audio"]["ref"] = new_audio_ref
        if new_audio_sha256 is not None:
            scene["audio"]["sha256"] = new_audio_sha256
        elif media_root is not None:
            scene["audio"]["sha256"] = resolve_media_sha256(new_audio_ref, media_root)
        else:
            raise ValueError("new_audio_ref exige new_audio_sha256 ou media_root")
    for field, value in (("pts_in", pts_in), ("pts_out", pts_out), ("source_in", source_in), ("source_out", source_out)):
        if value is not None:
            scene[field] = float(value)
    if caption_text is not None:
        if not isinstance(scene.get("caption"), dict):
            scene["caption"] = {"pts_in": scene["pts_in"], "pts_out": scene["pts_out"]}
        scene["caption"]["text"] = caption_text
    return new


def apply_correction_with_diff(timeline: dict, scene_id: str, **kwargs):
    new = apply_correction(timeline, scene_id, **kwargs)
    return new, diff_timeline(timeline, new)


def _check_label(label: str) -> str:
    if not isinstance(label, str) or not _LABEL_RE.match(label):
        raise ValueError(f"label de versao invalida: {label!r}")
    return label


def save_version(timeline: dict, versions_dir: str | Path, label: str) -> Path:
    path = Path(versions_dir) / f"{_check_label(label)}.json"
    write_timeline(timeline, path)
    return path


def load_version(versions_dir: str | Path, label: str) -> dict:
    return read_timeline(Path(versions_dir) / f"{_check_label(label)}.json")


def rollback_to_version(versions_dir: str | Path, label: str, output_path: str | Path) -> dict:
    """Restaura versao rotulada escrevendo em output_path. Retorna a timeline."""
    data = load_version(versions_dir, label)
    return write_timeline(data, output_path)


_DEFAULT_PROJECT_CANDIDATES = (
    Path.home() / "Movies/CapCut/User Data/Projects/com.lveditor.draft",
    Path.home() / "Library/Application Support/CapCut/User Data/Projects/com.lveditor.draft",
)


def detect_capcut(info_plist: str | Path = "/Applications/CapCut.app/Contents/Info.plist", projects_dir: str | Path | None = None) -> dict:
    """Detecta existencia/versao via Info.plist e conta subpastas de projetos.

    Retorno sanitizado: nunca inclui nomes/caminhos de projetos do usuario.
    Nao abre conteudo de projeto algum.
    """
    result = {
        "detected": False,
        "version": None,
        "bundle_id": None,
        "projects_dir_exists": False,
        "project_entry_count": None,
    }
    plist_path = Path(info_plist)
    if plist_path.is_file():
        try:
            with plist_path.open("rb") as handle:
                data = plistlib.load(handle)
        except Exception:
            data = {}
        result["detected"] = True
        result["version"] = data.get("CFBundleShortVersionString") or data.get("CFBundleVersion")
        result["bundle_id"] = data.get("CFBundleIdentifier")
    candidate = Path(projects_dir) if projects_dir is not None else next((c for c in _DEFAULT_PROJECT_CANDIDATES if c.is_dir()), None)
    if candidate is not None and candidate.is_dir():
        result["projects_dir_exists"] = True
        try:
            result["project_entry_count"] = sum(1 for p in candidate.iterdir() if p.is_dir())
        except OSError:
            result["project_entry_count"] = None
    return result
