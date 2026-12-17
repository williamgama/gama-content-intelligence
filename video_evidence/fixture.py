"""Fixture audiovisual original e determinística (somente stdlib).

Gera, em um diretório temporário escolhido pelo chamador, frames PPM (P6)
com cortes duros em tempos conhecidos, objeto retangular brilhante em
movimento retilíneo por cena sobre fundo distinto por cena, e um WAV mono
16-bit com segmentos conhecidos (silêncio/tom/ruído) alinhados às mesmas
fronteiras das cenas. Nenhum binário é versionado: a fixture nasce durante
os testes/execução a partir de código e, com a mesma semente, é idêntica.
"""

from __future__ import annotations

import math
import random
import struct
import wave
from dataclasses import asdict, dataclass, field
from pathlib import Path

# Padrão (ground truth) usado pelos testes: 3 cenas de 1 s, cortes em 1 s e 2 s.
DEFAULT_FPS = 10
DEFAULT_WIDTH = 32
DEFAULT_HEIGHT = 24
DEFAULT_SAMPLE_RATE = 8000
OBJECT_WIDTH = 6
OBJECT_HEIGHT = 4
OBJECT_COLOR = (255, 255, 255)


@dataclass(frozen=True)
class SceneSpec:
    start_sec: float
    end_sec: float
    background: tuple[int, int, int]
    object_start_xy: tuple[int, int]  # canto superior esquerdo do objeto
    object_end_xy: tuple[int, int]


@dataclass(frozen=True)
class AudioSegmentSpec:
    start_sec: float
    end_sec: float
    kind: str  # "silence" | "tone" | "noise"
    freq_hz: float = 220.0


@dataclass
class FixtureGroundTruth:
    fps: int
    width: int
    height: int
    duration_sec: float
    sample_rate: int
    seed: int
    with_audio: bool
    with_motion: bool
    scenes: list[SceneSpec]
    audio_segments: list[AudioSegmentSpec] = field(default_factory=list)
    frames_dir: str | None = None
    wav_path: str | None = None

    @property
    def cuts_sec(self) -> list[float]:
        """Tempos de corte: início de cada cena, exceto a primeira."""
        return [s.start_sec for s in self.scenes[1:]]

    def object_rect_at_frame(self, scene: SceneSpec, frame_in_scene: int, frames_in_scene: int) -> tuple[int, int, int, int]:
        """Retângulo (x, y, w, h) do objeto no frame; movimento linear."""
        if frames_in_scene <= 1 or not self.with_motion:
            x, y = scene.object_start_xy
        else:
            t = frame_in_scene / (frames_in_scene - 1)
            x = round(scene.object_start_xy[0] + t * (scene.object_end_xy[0] - scene.object_start_xy[0]))
            y = round(scene.object_start_xy[1] + t * (scene.object_end_xy[1] - scene.object_start_xy[1]))
        x = max(0, min(x, self.width - OBJECT_WIDTH))
        y = max(0, min(y, self.height - OBJECT_HEIGHT))
        return x, y, OBJECT_WIDTH, OBJECT_HEIGHT

    def object_center_at_frame(self, scene: SceneSpec, frame_in_scene: int, frames_in_scene: int) -> tuple[float, float]:
        x, y, w, h = self.object_rect_at_frame(scene, frame_in_scene, frames_in_scene)
        return (x + (w - 1) / 2.0, y + (h - 1) / 2.0)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["cuts_sec"] = self.cuts_sec
        return data


def default_scenes() -> list[SceneSpec]:
    return [
        SceneSpec(0.0, 1.0, (32, 32, 96), (2, 4), (22, 4)),     # horizontal ->
        SceneSpec(1.0, 2.0, (24, 96, 32), (14, 2), (14, 18)),   # vertical v
        SceneSpec(2.0, 3.0, (112, 32, 32), (2, 18), (22, 2)),   # diagonal
    ]


def default_audio_segments() -> list[AudioSegmentSpec]:
    return [
        AudioSegmentSpec(0.0, 1.0, "silence"),
        AudioSegmentSpec(1.0, 2.0, "tone", 220.0),
        AudioSegmentSpec(2.0, 3.0, "noise"),
    ]


def _render_frame(width: int, height: int, background: tuple[int, int, int], rect: tuple[int, int, int, int]) -> bytes:
    x0, y0, w, h = rect
    bg = bytes(background)
    obj = bytes(OBJECT_COLOR)
    out = bytearray()
    for y in range(height):
        row = bytearray()
        for x in range(width):
            row += obj if (x0 <= x < x0 + w and y0 <= y < y0 + h) else bg
        out += row
    header = f"P6\n{width} {height}\n255\n".encode("ascii")
    return header + bytes(out)


def _render_wav(path: Path, segments: list[AudioSegmentSpec], sample_rate: int, duration_sec: float, seed: int) -> None:
    rng = random.Random(seed)
    total = int(round(duration_sec * sample_rate))
    samples: list[float] = [0.0] * total
    for seg in segments:
        start = int(round(seg.start_sec * sample_rate))
        end = min(total, int(round(seg.end_sec * sample_rate)))
        for i in range(start, end):
            t = i / sample_rate
            if seg.kind == "silence":
                value = 0.0
            elif seg.kind == "tone":
                value = 0.5 * math.sin(2.0 * math.pi * seg.freq_hz * t)
            elif seg.kind == "noise":
                value = rng.uniform(-0.5, 0.5)
            else:
                raise ValueError(f"segmento de áudio desconhecido: {seg.kind!r}")
            samples[i] = value
    frames = b"".join(struct.pack("<h", max(-32767, min(32767, int(round(v * 32767))))) for v in samples)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(frames)


def generate_fixture(
    output_dir: str | Path,
    seed: int = 11,
    fps: int = DEFAULT_FPS,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    scenes: list[SceneSpec] | None = None,
    audio_segments: list[AudioSegmentSpec] | None = None,
    with_audio: bool = True,
    with_motion: bool = True,
) -> FixtureGroundTruth:
    """Escreve frames PPM e (opcionalmente) o WAV; retorna o ground truth.

    As fronteiras de cena e de áudio são as mesmas no padrão, de modo que o
    sincronismo audiovidual ideal é zero. Com ``with_motion=False`` o objeto
    fica parado na posição inicial de cada cena; com ``with_audio=False``
    nenhum WAV é escrito e ``wav_path``/``audio_segments`` são ``None``/``[]``.
    """
    out = Path(output_dir)
    frames_dir = out / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene_list = scenes if scenes is not None else default_scenes()
    duration = scene_list[-1].end_sec
    total_frames = int(round(duration * fps))

    frame_index = 0
    for scene in scene_list:
        n = int(round((scene.end_sec - scene.start_sec) * fps))
        for local in range(n):
            # FixtureGroundTruth temporário só para reusar a geometria.
            helper = FixtureGroundTruth(
                fps=fps, width=width, height=height, duration_sec=duration,
                sample_rate=sample_rate, seed=seed, with_audio=with_audio,
                with_motion=with_motion, scenes=scene_list,
            )
            rect = helper.object_rect_at_frame(scene, local, n)
            (frames_dir / f"frame_{frame_index:03d}.ppm").write_bytes(
                _render_frame(width, height, scene.background, rect)
            )
            frame_index += 1
    assert frame_index == total_frames, (frame_index, total_frames)

    wav_path: Path | None = None
    seg_list: list[AudioSegmentSpec] = []
    if with_audio:
        seg_list = audio_segments if audio_segments is not None else default_audio_segments()
        wav_path = out / "audio.wav"
        _render_wav(wav_path, seg_list, sample_rate, duration, seed)

    return FixtureGroundTruth(
        fps=fps, width=width, height=height, duration_sec=duration,
        sample_rate=sample_rate, seed=seed, with_audio=with_audio,
        with_motion=with_motion, scenes=scene_list, audio_segments=seg_list,
        frames_dir=str(frames_dir), wav_path=str(wav_path) if wav_path else None,
    )
