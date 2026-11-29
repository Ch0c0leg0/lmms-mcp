"""Tests for standard-library-only WAV analysis."""

from __future__ import annotations

import math
import struct
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lmms_mcp.audio.analysis import analyze_wav


def _write_pcm16(path: Path, samples: list[int], samplerate: int = 44100) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(samplerate)
        w.writeframes(b"".join(struct.pack("<h", s) for s in samples))


def test_analyze_silent_wav(tmp_path):
    path = tmp_path / "silent.wav"
    _write_pcm16(path, [0] * 44100)
    result = analyze_wav(str(path))
    assert result["channels"] == 1
    assert result["samplerate"] == 44100
    assert result["peak"] == 0.0
    assert result["rms_dbfs"] == -120.0
    assert result["silence_ratio"] == 1.0
    assert result["clipping_ratio"] == 0.0


def test_analyze_tone_and_clipping(tmp_path):
    path = tmp_path / "tone.wav"
    samplerate = 44100
    samples = [int(12000 * math.sin(2 * math.pi * 440 * i / samplerate)) for i in range(samplerate)]
    samples[0] = 32767
    samples[1] = -32768
    _write_pcm16(path, samples, samplerate)
    result = analyze_wav(str(path))
    assert 0.25 < result["rms"] < 0.35
    assert result["peak"] == 1.0
    assert result["clipping_ratio"] > 0
    assert result["silence_ratio"] == 0.0


def test_analyze_float_wav(tmp_path):
    """LMMS --float renders format tag 3, which wave.open cannot read."""
    path = tmp_path / "float.wav"
    samplerate = 44100
    frames = [0.25] * samplerate
    pcm = b"".join(struct.pack("<f", v) for v in frames)
    fmt = struct.pack("<HHIIHH", 3, 1, samplerate, samplerate * 4, 4, 32)
    chunks = b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack("<I", len(pcm)) + pcm
    path.write_bytes(b"RIFF" + struct.pack("<I", 4 + len(chunks)) + b"WAVE" + chunks)
    result = analyze_wav(str(path))
    assert result["format"] == "IEEE float"
    assert abs(result["peak"] - 0.25) < 1e-6
