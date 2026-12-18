"""Ponto de entrada: python -m video_evidence frames_dir [wav] --out mapa.json."""

from .analyzer import main

if __name__ == "__main__":
    raise SystemExit(main())
