"""Objective WAV analysis using only the Python standard library.

The MCP cannot listen to audio, but it can report measurable properties of a
rendered file: level, dynamics, silence/clipping and a rough tempo estimate.
"""

from __future__ import annotations

import math
import struct
from pathlib import Path
from typing import Any


def _read_wav(path: Path) -> tuple[dict[str, Any], bytes]:
    data = path.read_bytes()
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError("Not a RIFF/WAVE file")
    fmt: dict[str, Any] | None = None
    pcm = b""
    pos = 12
    while pos + 8 <= len(data):
        cid = data[pos : pos + 4]
        size = struct.unpack_from("<I", data, pos + 4)[0]
        body = data[pos + 8 : pos + 8 + size]
        if cid == b"fmt " and len(body) >= 16:
            (
                audio_format,
                channels,
                samplerate,
                _byte_rate,
                _block_align,
                bits,
            ) = struct.unpack_from("<HHIIHH", body, 0)
            fmt = {
                "audio_format": audio_format,
                "channels": channels,
                "samplerate": samplerate,
                "bits_per_sample": bits,
            }
        elif cid == b"data":
            pcm = body
        pos += 8 + size + (size % 2)
        if fmt is not None and pcm:
            break
    if fmt is None:
        raise ValueError("Missing fmt chunk")
    if not pcm:
        raise ValueError("Missing or empty data chunk")
    return fmt, pcm


def _decode(fmt: dict[str, Any], pcm: bytes, max_frames: int) -> list[float]:
    """Decode interleaved PCM to a mono list of floats in [-1, 1]."""
    channels = max(1, int(fmt["channels"]))
    bits = int(fmt["bits_per_sample"])
    audio_format = int(fmt["audio_format"])
    frame_size = channels * (bits // 8)
    if frame_size <= 0:
        raise ValueError("Unsupported sample width")
    frame_count = min(len(pcm) // frame_size, max_frames)
    usable_channels = min(channels, 8)  # avoid pathological channel counts
    mono = [0.0] * frame_count

    if audio_format in (1, 0xFFFE) and bits in (8, 16, 24, 32):
        if bits == 8:
            for frame in range(frame_count):
                base = frame * frame_size
                mono[frame] = sum((pcm[base + c] - 128) / 128.0 for c in range(usable_channels)) / usable_channels
        elif bits == 16:
            import array

            arr = array.array("h")
            arr.frombytes(pcm[: frame_count * frame_size])
            if sys_byteorder_big():
                arr.byteswap()
            for frame in range(frame_count):
                base = frame * channels
                mono[frame] = sum(arr[base + c] / 32768.0 for c in range(usable_channels)) / usable_channels
        elif bits == 24:
            for frame in range(frame_count):
                base = frame * frame_size
                total = 0.0
                for c in range(usable_channels):
                    off = base + c * 3
                    value = pcm[off] | (pcm[off + 1] << 8) | (pcm[off + 2] << 16)
                    if value & 0x800000:
                        value -= 0x1000000
                    total += value / 8388608.0
                mono[frame] = total / usable_channels
        else:  # 32-bit integer
            import array

            arr = array.array("i")
            arr.frombytes(pcm[: frame_count * frame_size])
            if sys_byteorder_big():
                arr.byteswap()
            for frame in range(frame_count):
                base = frame * channels
                mono[frame] = sum(arr[base + c] / 2147483648.0 for c in range(usable_channels)) / usable_channels
    elif audio_format == 3 and bits in (32, 64):
        import array

        code = "f" if bits == 32 else "d"
        arr = array.array(code)
        arr.frombytes(pcm[: frame_count * frame_size])
        if sys_byteorder_big():
            arr.byteswap()
        for frame in range(frame_count):
            base = frame * channels
            mono[frame] = sum(arr[base + c] for c in range(usable_channels)) / usable_channels
    else:
        raise ValueError(f"Unsupported WAV format: format={audio_format}, bits={bits}")
    return mono


def sys_byteorder_big() -> bool:
    import sys

    return sys.byteorder == "big"


def _dbfs(value: float) -> float:
    # Clamp so the result is JSON-serialisable for MCP clients.
    return max(-120.0, 20.0 * math.log10(value)) if value > 0 else -120.0


def _estimate_bpm(samples: list[float], samplerate: int) -> float | None:
    """Rough BPM estimate from energy onsets (60-200 BPM)."""
    if len(samples) < samplerate:
        return None
    hop = max(1, int(samplerate * 0.01))  # 10 ms frames
    energies: list[float] = []
    for start in range(0, len(samples) - hop + 1, hop):
        chunk = samples[start : start + hop]
        energies.append(sum(s * s for s in chunk) / hop)
    if len(energies) < 40:
        return None
    onset = [max(0.0, energies[i] - energies[i - 1]) for i in range(1, len(energies))]
    mean = sum(onset) / len(onset)
    onset = [max(0.0, v - mean) for v in onset]
    total = sum(onset)
    if total <= 0:
        return None
    # correlation for beat periods 0.3 .. 1.0 s
    best_lag, best_score = 0, -1.0
    for lag in range(max(4, int(0.3 / 0.01)), min(len(onset) - 1, int(1.0 / 0.01)) + 1):
        score = sum(onset[i] * onset[i + lag] for i in range(len(onset) - lag))
        if score > best_score:
            best_score, best_lag = score, lag
    if best_lag <= 0:
        return None
    bpm = 60.0 / (best_lag * 0.01)
    while bpm < 90:
        bpm *= 2
    while bpm > 180:
        bpm /= 2
    return round(bpm, 1)


def analyze_wav(path: str, max_seconds: float = 60.0) -> dict[str, Any]:
    """Return objective metrics for a PCM or IEEE-float WAV file."""
    p = Path(path).expanduser().resolve()
    fmt, pcm = _read_wav(p)
    samplerate = int(fmt["samplerate"])
    max_frames = max(1, int(max_seconds * samplerate))
    samples = _decode(fmt, pcm, max_frames)
    if not samples:
        raise ValueError("No decodable samples")

    peak = max(abs(s) for s in samples)
    mean_square = sum(s * s for s in samples) / len(samples)
    rms = math.sqrt(mean_square)
    dc = sum(samples) / len(samples)
    abs_sum = sum(abs(s) for s in samples) / len(samples)
    clipped = sum(1 for s in samples if abs(s) >= 0.999) / len(samples)

    # silence ratio using 20 ms windows
    win = max(1, int(samplerate * 0.02))
    threshold = 10 ** (-60 / 20)
    silent_windows = 0
    windows = 0
    for start in range(0, len(samples) - win + 1, win):
        chunk = samples[start : start + win]
        wrms = math.sqrt(sum(s * s for s in chunk) / win)
        windows += 1
        if wrms < threshold:
            silent_windows += 1

    return {
        "path": str(p),
        "format": "IEEE float" if fmt["audio_format"] == 3 else "PCM integer",
        "channels": int(fmt["channels"]),
        "samplerate": samplerate,
        "bits_per_sample": int(fmt["bits_per_sample"]),
        "analyzed_seconds": round(len(samples) / samplerate, 3),
        "peak": round(peak, 6),
        "peak_dbfs": round(_dbfs(peak), 2),
        "rms": round(rms, 6),
        "rms_dbfs": round(_dbfs(rms), 2),
        "mean_abs": round(abs_sum, 6),
        "dc_offset": round(dc, 6),
        "clipping_ratio": round(clipped, 6),
        "silence_ratio": round(silent_windows / windows, 6) if windows else None,
        "estimated_bpm": _estimate_bpm(samples, samplerate),
    }
