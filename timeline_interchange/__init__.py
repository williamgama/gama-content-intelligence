"""Intercambio de timeline em formato aberto proprio (stdlib apenas)."""

from .edl import (
    export_edl,
    export_edl_to_file,
    parse_edl,
    parse_edl_file,
    seconds_to_timecode,
    timecode_to_seconds,
)
from .timeline import (
    FORMAT,
    FORMAT_VERSION,
    apply_correction,
    apply_correction_with_diff,
    build_synthetic_timeline,
    compute_sha256,
    detect_capcut,
    diff_timeline,
    load_version,
    read_timeline,
    relink_timeline,
    resolve_media_sha256,
    rollback_to_version,
    save_version,
    validate_timeline,
    write_timeline,
)

__version__ = "0.1.0"
__all__ = [
    "FORMAT",
    "FORMAT_VERSION",
    "apply_correction",
    "apply_correction_with_diff",
    "build_synthetic_timeline",
    "compute_sha256",
    "detect_capcut",
    "diff_timeline",
    "export_edl",
    "export_edl_to_file",
    "load_version",
    "parse_edl",
    "parse_edl_file",
    "read_timeline",
    "relink_timeline",
    "resolve_media_sha256",
    "rollback_to_version",
    "save_version",
    "seconds_to_timecode",
    "timecode_to_seconds",
    "validate_timeline",
    "write_timeline",
]
