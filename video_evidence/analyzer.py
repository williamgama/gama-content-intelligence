"""Analyzer audiovisual em stdlib: cortes, movimento, áudio e sincronismo.

Entrada: um diretório de frames PPM (P6) e, opcionalmente, um WAV mono.
Saída: mapa temporal em dict/JSON com cortes candidatos, centróides e
deslocamentos por frame, janelas de áudio classificadas por RMS e taxa de
zero-crossing, sincronismo entre fronteiras audiovisuais e métricas contra
o ground truth (precisão/recall de cortes com tolerância declarada,
cobertura, acurácia de áudio e offset).

Limites declarados: cortes duros entre fundos distintos; objeto brilhante
sobre fundo escuro para o centróide; áudio sintético puro
(silêncio/tom/ruído) em janelas não sobrepostas. Nada disto valida fala,
música ou voz real.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import struct
import wave
from dataclasses import dataclass, field
from pathlib import Path

SCHEMA_VERSION = "gci-011-video-evidence/1"

DEFAULT_CUT_THRESHOLD = 25.0      # diferença absoluta média (0-255) entre frames
DEFAULT_CUT_TOLERANCE_SEC = 0.15  # tolerância de pareamento de cortes
DEFAULT_AUDIO_WINDOW_SEC = 0.1
DEFAULT_RMS_SILENCE = 0.01
DEFAULT_ZCR_NOISE = 0.20
DEFAULT_BRIGHTNESS_MIN = 180      # luminância mínima do objeto (centróide)


@dataclass
class Frame:
    index: int
    time_sec: float
    width: int
    height: int
    pixels: bytes  # RGB, linha maior, 3 bytes/pixel


# ------------------------------------------------------------------- vídeo
def read_ppm(path: str | Path) -> tuple[int, int, bytes]:
    data = Path(path).read_bytes()
    if not data.startswith(b"P6"):
        raise ValueError(f"PPM esperado (P6): {path}")
    # Tokens de cabeçalho separados por whitespace; comentários '#' pulados.
    tokens: list[bytes] = []
    i = 2
    while len(tokens) < 3:
        while i < len(data) and data[i : i + 1].isspace():
            i += 1
        if data[i : i + 1] == b"#":
            while i < len(data) and data[i : i + 1] != b"\n":
                i += 1
            continue
        start = i
        while i < len(data) and not data[i : i + 1].isspace():
            i += 1
        tokens.append(data[start:i])
    i += 1  # um único whitespace após maxval
    width, height, maxval = int(tokens[0]), int(tokens[1]), int(tokens[2])
    if maxval != 255:
        raise ValueError(f"maxval não suportado (esperado 255): {maxval}")
    pixels = data[i:]
    expected = width * height * 3
    if len(pixels) < expected:
        raise ValueError(f"pixels truncados em {path}: {len(pixels)} < {expected}")
    return width, height, pixels[:expected]


def load_frames(frames_dir: str | Path, fps: int) -> list[Frame]:
    paths = sorted(Path(frames_dir).glob("*.ppm"))
    if not paths:
        raise ValueError(f"nenhum frame PPM em {frames_dir}")
    frames: list[Frame] = []
    for idx, path in enumerate(paths):
        width, height, pixels = read_ppm(path)
        frames.append(Frame(idx, idx / fps, width, height, pixels))
    return frames


def frame_mean_abs_diff(a: Frame, b: Frame) -> float:
    if a.pixels == b.pixels:
        return 0.0
    total = 0
    pa, pb = a.pixels, b.pixels
    for k in range(0, len(pa), 3):
        total += abs(pa[k] - pb[k]) + abs(pa[k + 1] - pb[k + 1]) + abs(pa[k + 2] - pb[k + 2])
    return total / (a.width * a.height * 3)


def detect_cuts(frames: list[Frame], threshold: float = DEFAULT_CUT_THRESHOLD) -> list[dict]:
    """Corte candidato quando a diferença média ao frame anterior passa do limiar."""
    cuts: list[dict] = []
    for prev, cur in zip(frames, frames[1:]):
        diff = frame_mean_abs_diff(prev, cur)
        if diff > threshold:
            cuts.append({
                "time_sec": round(cur.time_sec, 6),
                "frame_index": cur.index,
                "mean_abs_diff": round(diff, 4),
            })
    return cuts


def estimate_centroid(frame: Frame, brightness_min: int = DEFAULT_BRIGHTNESS_MIN) -> tuple[float, float] | None:
    """Centroide dos pixels brilhantes (objeto da fixture sobre fundo escuro)."""
    sx = sy = n = 0
    px = frame.pixels
    for p in range(frame.width * frame.height):
        k = 3 * p
        lum = 0.299 * px[k] + 0.587 * px[k + 1] + 0.114 * px[k + 2]
        if lum >= brightness_min:
            sx += p % frame.width
            sy += p // frame.width
            n += 1
    if n == 0:
        return None
    return (sx / n, sy / n)


def estimate_motion(frames: list[Frame], cut_frame_indices: set[int],
                    brightness_min: int = DEFAULT_BRIGHTNESS_MIN) -> tuple[list[dict], dict]:
    """Centróides por frame e deslocamento ao anterior (None no 1º e após corte)."""
    motion: list[dict] = []
    segments: dict[int, list[float]] = {}
    segment_id = 0
    displacements: list[float] = []
    prev_centroid: tuple[float, float] | None = None
    for frame in frames:
        if frame.index in cut_frame_indices:
            segment_id += 1
            prev_centroid = None
        centroid = estimate_centroid(frame, brightness_min)
        displacement = None
        if centroid is not None and prev_centroid is not None:
            displacement = round(math.hypot(centroid[0] - prev_centroid[0], centroid[1] - prev_centroid[1]), 6)
            displacements.append(displacement)
            segments.setdefault(segment_id, []).append(displacement)
        motion.append({
            "frame_index": frame.index,
            "time_sec": round(frame.time_sec, 6),
            "segment": segment_id,
            "centroid_xy": [round(centroid[0], 4), round(centroid[1], 4)] if centroid else None,
            "displacement_px": displacement,
        })
        prev_centroid = centroid
    summary = {
        "mean_displacement_px": round(statistics.fmean(displacements), 6) if displacements else None,
        "max_displacement_px": max(displacements) if displacements else None,
        "n_displacements": len(displacements),
        "per_segment_mean_displacement_px": {
            str(k): round(statistics.fmean(v), 6) for k, v in sorted(segments.items())
        },
    }
    return motion, summary


# ------------------------------------------------------------------- áudio
def read_wav_mono(path: str | Path) -> tuple[int, list[float]]:
    with wave.open(str(path), "rb") as wav:
        nchannels = wav.getnchannels()
        sampwidth = wav.getsampwidth()
        sample_rate = wav.getframerate()
        raw = wav.readframes(wav.getnframes())
    if nchannels != 1:
        raise ValueError(f"WAV mono esperado, canais={nchannels}")
    if sampwidth == 2:
        count = len(raw) // 2
        samples = [v / 32768.0 for v in struct.unpack(f"<{count}h", raw[: count * 2])]
    elif sampwidth == 1:
        samples = [(b - 128) / 128.0 for b in raw]
    else:
        raise ValueError(f"sampwidth não suportado: {sampwidth}")
    return sample_rate, samples


def classify_audio_windows(samples: list[float], sample_rate: int,
                           window_sec: float = DEFAULT_AUDIO_WINDOW_SEC,
                           rms_silence: float = DEFAULT_RMS_SILENCE,
                           zcr_noise: float = DEFAULT_ZCR_NOISE) -> list[dict]:
    size = max(1, int(round(window_sec * sample_rate)))
    windows: list[dict] = []
    for start in range(0, len(samples), size):
        chunk = samples[start : start + size]
        if not chunk:
            continue
        rms = math.sqrt(sum(v * v for v in chunk) / len(chunk))
        crossings = sum(1 for a, b in zip(chunk, chunk[1:]) if (a < 0) != (b < 0))
        zcr = crossings / max(1, len(chunk) - 1)
        if rms < rms_silence:
            label = "silence"
        elif zcr > zcr_noise:
            label = "noise"
        else:
            label = "tone"
        windows.append({
            "start_sec": round(start / sample_rate, 6),
            "end_sec": round((start + len(chunk)) / sample_rate, 6),
            "rms": round(rms, 6),
            "zero_crossing_rate": round(zcr, 6),
            "label": label,
        })
    return windows


def audio_boundaries(windows: list[dict]) -> list[float]:
    return [cur["start_sec"] for prev, cur in zip(windows, windows[1:]) if cur["label"] != prev["label"]]


# ------------------------------------------------------- sincronismo/métricas
def evaluate_cuts(detected_times: list[float], ground_truth_times: list[float],
                  tolerance_sec: float = DEFAULT_CUT_TOLERANCE_SEC) -> dict:
    """Pareamento guloso: cada GT casa no detectado não usado mais próximo."""
    remaining = list(detected_times)
    matched: list[dict] = []
    missed: list[float] = []
    for gt in ground_truth_times:
        best = min(remaining, key=lambda d: abs(d - gt), default=None)
        if best is not None and abs(best - gt) <= tolerance_sec:
            remaining.remove(best)
            matched.append({"ground_truth_sec": gt, "detected_sec": best, "error_sec": round(best - gt, 6)})
        else:
            missed.append(gt)
    tp, fp, fn = len(matched), len(remaining), len(missed)
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None
    f1 = (2 * precision * recall / (precision + recall)) if (precision and recall) else None
    return {
        "tolerance_sec": tolerance_sec,
        "true_positives": tp, "false_positives": fp, "false_negatives": fn,
        "precision": round(precision, 6) if precision is not None else None,
        "recall": round(recall, 6) if recall is not None else None,
        "f1": round(f1, 6) if f1 is not None else None,
        "matched": matched,
        "false_positive_sec": remaining,
        "false_negative_sec": missed,
    }


def evaluate_audio(windows: list[dict], ground_truth_segments: list[dict]) -> dict:
    """Acurácia usando o centro de cada janela contra o segmento GT que o contém."""
    correct = total = 0
    for win in windows:
        center = (win["start_sec"] + win["end_sec"]) / 2.0
        gt = next((s for s in ground_truth_segments if s["start_sec"] <= center < s["end_sec"]), None)
        if gt is None:
            continue
        total += 1
        correct += int(win["label"] == gt["kind"])
    return {
        "correct_windows": correct,
        "total_windows": total,
        "accuracy": round(correct / total, 6) if total else None,
    }


def measure_sync(video_cut_times: list[float], audio_boundary_times: list[float],
                 tolerance_sec: float = DEFAULT_CUT_TOLERANCE_SEC) -> dict:
    pairs: list[dict] = []
    used: set[int] = set()
    for vt in video_cut_times:
        best_i, best_err = None, None
        for i, at in enumerate(audio_boundary_times):
            if i in used:
                continue
            err = abs(at - vt)
            if best_err is None or err < best_err:
                best_i, best_err = i, err
        if best_i is not None and best_err is not None and best_err <= tolerance_sec:
            used.add(best_i)
            pairs.append({
                "video_cut_sec": vt,
                "audio_boundary_sec": audio_boundary_times[best_i],
                "offset_sec": round(audio_boundary_times[best_i] - vt, 6),
            })
    offsets = [p["offset_sec"] for p in pairs]
    return {
        "tolerance_sec": tolerance_sec,
        "matched_pairs": pairs,
        "n_video_cuts": len(video_cut_times),
        "n_audio_boundaries": len(audio_boundary_times),
        "n_matched": len(pairs),
        "unmatched_video_cuts_sec": [v for v in video_cut_times if all(p["video_cut_sec"] != v for p in pairs)],
        "unmatched_audio_boundaries_sec": [a for i, a in enumerate(audio_boundary_times) if i not in used],
        "mean_offset_sec": round(statistics.fmean(offsets), 6) if offsets else None,
        "mean_abs_offset_sec": round(statistics.fmean(abs(o) for o in offsets), 6) if offsets else None,
    }


# ------------------------------------------------------------------- mapa
@dataclass
class AnalysisConfig:
    cut_threshold: float = DEFAULT_CUT_THRESHOLD
    cut_tolerance_sec: float = DEFAULT_CUT_TOLERANCE_SEC
    audio_window_sec: float = DEFAULT_AUDIO_WINDOW_SEC
    rms_silence: float = DEFAULT_RMS_SILENCE
    zcr_noise: float = DEFAULT_ZCR_NOISE
    brightness_min: int = DEFAULT_BRIGHTNESS_MIN


def build_temporal_map(frames_dir: str | Path, wav_path: str | Path | None = None,
                       fps: int = 10, ground_truth: dict | None = None,
                       config: AnalysisConfig | None = None) -> dict:
    cfg = config or AnalysisConfig()
    frames = load_frames(frames_dir, fps)
    cuts = detect_cuts(frames, cfg.cut_threshold)
    cut_times = [c["time_sec"] for c in cuts]
    motion, motion_summary = estimate_motion(frames, {c["frame_index"] for c in cuts}, cfg.brightness_min)

    sample_rate: int | None = None
    windows: list[dict] = []
    boundaries: list[float] = []
    audio_duration = 0.0
    if wav_path is not None:
        sample_rate, samples = read_wav_mono(wav_path)
        audio_duration = len(samples) / sample_rate
        windows = classify_audio_windows(samples, sample_rate, cfg.audio_window_sec, cfg.rms_silence, cfg.zcr_noise)
        boundaries = audio_boundaries(windows)

    video_duration = (frames[-1].time_sec + 1.0 / fps) if frames else 0.0
    duration = max(video_duration, audio_duration)
    sync = measure_sync(cut_times, boundaries, cfg.cut_tolerance_sec)

    metrics: dict = {
        "cuts": None, "audio": None,
        "coverage_video": round(video_duration / duration, 6) if duration else None,
        "coverage_audio": round(audio_duration / duration, 6) if duration else None,
        "mean_abs_sync_offset_sec": sync["mean_abs_offset_sec"],
    }
    if ground_truth is not None:
        metrics["cuts"] = evaluate_cuts(cut_times, list(ground_truth.get("cuts_sec", [])), cfg.cut_tolerance_sec)
        if windows and ground_truth.get("audio_segments"):
            metrics["audio"] = evaluate_audio(windows, list(ground_truth["audio_segments"]))
        elif not windows:
            metrics["audio"] = {"correct_windows": 0, "total_windows": 0, "accuracy": None}

    return {
        "schema_version": SCHEMA_VERSION,
        "provenance": "fixture sintética original (GCI-011 frente B); sem mídia de terceiros",
        "fps": fps,
        "frame_width": frames[0].width if frames else None,
        "frame_height": frames[0].height if frames else None,
        "n_frames": len(frames),
        "duration_sec": round(duration, 6),
        "video_duration_sec": round(video_duration, 6),
        "sample_rate": sample_rate,
        "audio_duration_sec": round(audio_duration, 6) if wav_path else None,
        "thresholds": {
            "cut_mean_abs_diff": cfg.cut_threshold,
            "cut_tolerance_sec": cfg.cut_tolerance_sec,
            "audio_window_sec": cfg.audio_window_sec,
            "rms_silence_max": cfg.rms_silence,
            "zero_crossing_rate_noise_min": cfg.zcr_noise,
            "centroid_brightness_min": cfg.brightness_min,
        },
        "cuts": cuts,
        "motion": motion,
        "motion_summary": motion_summary,
        "audio_windows": windows,
        "audio_boundaries_sec": boundaries,
        "sync": sync,
        "metrics": metrics,
        "ground_truth": ground_truth,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mapa temporal GCI-011 (PPM + WAV mono, stdlib).")
    parser.add_argument("frames_dir")
    parser.add_argument("wav_path", nargs="?")
    parser.add_argument("--fps", type=int, default=10)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    result = build_temporal_map(args.frames_dir, args.wav_path, fps=args.fps)
    Path(args.out).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
