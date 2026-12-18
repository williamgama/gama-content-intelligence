"""Evidência audiovisual sintética GCI-011 frente B (somente stdlib)."""

from .analyzer import (
    AnalysisConfig,
    audio_boundaries,
    build_temporal_map,
    classify_audio_windows,
    detect_cuts,
    estimate_centroid,
    estimate_motion,
    evaluate_audio,
    evaluate_cuts,
    load_frames,
    measure_sync,
    read_ppm,
    read_wav_mono,
)
from .fixture import SceneSpec, AudioSegmentSpec, FixtureGroundTruth, generate_fixture

__all__ = [
    "AnalysisConfig", "SceneSpec", "AudioSegmentSpec", "FixtureGroundTruth",
    "generate_fixture", "load_frames", "read_ppm", "detect_cuts",
    "estimate_centroid", "estimate_motion", "read_wav_mono",
    "classify_audio_windows", "audio_boundaries", "measure_sync",
    "evaluate_cuts", "evaluate_audio", "build_temporal_map",
]
