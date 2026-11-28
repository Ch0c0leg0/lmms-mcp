"""Audio, MIDI, rendering, and export MCP tools."""

from __future__ import annotations

import subprocess
import wave
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import LMMSRuntimeError, ProjectError
from ..project.safety import is_lmms_running


def _lmms(settings) -> str:
    return settings.lmms_executable


def _run(settings, args: list[str], timeout: int = 300) -> dict:
    proc = subprocess.run([_lmms(settings)] + args, capture_output=True, text=True, timeout=timeout)
    return {"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}


def _lmmsrc_path() -> Path:
    return Path.home() / ".lmmsrc.xml"


def _read_lmmsrc() -> Any:
    import xml.etree.ElementTree as ET

    p = _lmmsrc_path()
    if not p.exists():
        raise FileNotFoundError(str(p))
    return ET.parse(p)


def _write_lmmsrc(tree) -> None:
    import os
    import tempfile
    import time

    p = _lmmsrc_path()
    fd, tmp = tempfile.mkstemp(prefix=".lmmsrc_", dir=str(p.parent))
    os.close(fd)
    tmp_path = Path(tmp)
    tree.write(tmp_path, encoding="utf-8", xml_declaration=True)
    # ensure doctype; ElementTree loses doctype
    content = tmp_path.read_text(encoding="utf-8")
    if "<!DOCTYPE lmms-config-file>" not in content:
        if "<?xml version=" in content:
            content = content.replace(
                content.split("?>", 1)[0] + "?>",
                "<?xml version='1.0'?>\n<!DOCTYPE lmms-config-file>",
                1,
            )
        else:
            content = "<?xml version='1.0'?>\n<!DOCTYPE lmms-config-file>\n" + content
    tmp_path.write_text(content, encoding="utf-8")

    # Retry replace for Windows locks
    last_exc = None
    for _ in range(20):
        try:
            os.replace(tmp_path, p)
            last_exc = None
            break
        except PermissionError as exc:
            last_exc = exc
            time.sleep(0.1)
    if last_exc is not None:
        try:
            if p.exists():
                os.remove(p)
            os.replace(tmp_path, p)
            last_exc = None
        except PermissionError as exc:
            last_exc = exc
    if last_exc is not None:
        raise last_exc


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    settings = ctx.settings

    @mcp.tool(name="lmms_get_transport_state", description="Get transport state (unknown without native bridge).")
    def lmms_get_transport_state() -> dict:
        return {"state": "unknown", "reason": "Native bridge unavailable.", "lmms_running": is_lmms_running()}

    @mcp.tool(name="lmms_list_audio_devices", description="Report configured audio settings (device enumeration not supported).")
    def lmms_list_audio_devices() -> dict:
        try:
            tree = _read_lmmsrc()
            root = tree.getroot()
            mixer = root.find("mixer")
            audio_portaudio = root.find("audioportaudio")
            audio_sdl = root.find("audiosdl")
            return {
                "audiodev": mixer.get("audiodev") if mixer is not None else None,
                "mididev": mixer.get("mididev") if mixer is not None else None,
                "framesperaudiobuffer": mixer.get("framesperaudiobuffer") if mixer is not None else None,
                "hqaudio": mixer.get("hqaudio") if mixer is not None else None,
                "portaudio_device": audio_portaudio.get("device") if audio_portaudio is not None else None,
                "portaudio_backend": audio_portaudio.get("backend") if audio_portaudio is not None else None,
                "sdl_device": audio_sdl.get("device") if audio_sdl is not None else None,
                "note": "Device enumeration not implemented; shows configured values only.",
            }
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(name="lmms_get_audio_settings", description="Get audio settings from .lmmsrc.xml.")
    def lmms_get_audio_settings() -> dict:
        return lmms_list_audio_devices()

    @mcp.tool(name="lmms_set_audio_settings", description="Set basic audio settings in .lmmsrc.xml.")
    def lmms_set_audio_settings(framesperaudiobuffer: int | None = None, hqaudio: int | None = None, audiodev: str | None = None) -> dict:
        tree = _read_lmmsrc()
        root = tree.getroot()
        mixer = root.find("mixer")
        if mixer is None:
            raise LMMSRuntimeError("No mixer element in .lmmsrc.xml")
        if framesperaudiobuffer is not None:
            mixer.set("framesperaudiobuffer", str(framesperaudiobuffer))
        if hqaudio is not None:
            mixer.set("hqaudio", str(hqaudio))
        if audiodev is not None:
            mixer.set("audiodev", audiodev)
        _write_lmmsrc(tree)
        return {"ok": True}

    @mcp.tool(name="lmms_list_midi_devices", description="Report configured MIDI device.")
    def lmms_list_midi_devices() -> dict:
        try:
            tree = _read_lmmsrc()
            root = tree.getroot()
            mixer = root.find("mixer")
            return {"mididev": mixer.get("mididev") if mixer is not None else None, "note": "Enumeration not supported."}
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(name="lmms_get_midi_settings", description="Get MIDI settings.")
    def lmms_get_midi_settings() -> dict:
        return lmms_list_midi_devices()

    @mcp.tool(name="lmms_set_midi_settings", description="Set MIDI device in .lmmsrc.xml.")
    def lmms_set_midi_settings(mididev: str) -> dict:
        tree = _read_lmmsrc()
        root = tree.getroot()
        mixer = root.find("mixer")
        if mixer is None:
            raise LMMSRuntimeError("No mixer element")
        mixer.set("mididev", mididev)
        _write_lmmsrc(tree)
        return {"ok": True, "mididev": mididev}

    @mcp.tool(name="lmms_import_midi", description="Import a MIDI/Hydrogen file using LMMS CLI.")
    def lmms_import_midi(input_path: str, exit_after: bool = True) -> dict:
        args = ["--import", input_path]
        if exit_after:
            args.append("-e")
        res = _run(settings, args, timeout=120)
        return {"returncode": res["returncode"], "stdout": res["stdout"], "stderr": res["stderr"]}

    @mcp.tool(name="lmms_export_midi_if_supported", description="MIDI export capability check.")
    def lmms_export_midi_if_supported() -> dict:
        return {"supported": False, "reason": "MIDI export is not available via CLI in this LMMS build; GUI export exists but is not automated reliably."}

    @mcp.tool(name="lmms_render_audio", description="Render a project to audio using LMMS CLI.")
    def lmms_render_audio(project_path: str, output_path: str, format: str = "wav", bitrate: int = 160, samplerate: int = 44100, float_depth: bool = False, loop: bool = False, interpolation: str = "sincbest") -> dict:
        args = ["render", project_path, "-o", output_path, "-f", format, "-b", str(bitrate), "-s", str(samplerate), "-i", interpolation]
        if float_depth:
            args.append("-a")
        if loop:
            args.append("-l")
        res = _run(settings, args, timeout=600)
        # validate
        validation = _validate_audio(output_path, format)
        return {"render": res, "validation": validation}

    @mcp.tool(name="lmms_render_tracks", description="Render each track to a separate audio file.")
    def lmms_render_tracks(project_path: str, output_dir: str, format: str = "wav", bitrate: int = 160, samplerate: int = 44100) -> dict:
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        args = ["rendertracks", project_path, "-o", output_dir, "-f", format, "-b", str(bitrate), "-s", str(samplerate)]
        res = _run(settings, args, timeout=600)
        return {"render": res, "output_dir": output_dir}

    @mcp.tool(name="lmms_make_project_bundle", description="Project bundle capability check.")
    def lmms_make_project_bundle() -> dict:
        return {"supported": False, "reason": "makebundle is not available in this LMMS binary."}

    @mcp.tool(name="lmms_validate_audio", description="Validate an audio output file.")
    def lmms_validate_audio(path: str) -> dict:
        return _validate_audio(path, Path(path).suffix.lstrip("."))


def _validate_audio(path: str, fmt: str) -> dict:
    p = Path(path)
    if not p.exists():
        return {"exists": False, "valid": False, "reason": "File not found"}
    size = p.stat().st_size
    if size == 0:
        return {"exists": True, "valid": False, "reason": "Empty file", "size": size}
    result = {"exists": True, "size": size}
    if fmt.lower() == "wav":
        try:
            with wave.open(str(p), "rb") as w:
                result.update(
                    {
                        "valid": True,
                        "channels": w.getnchannels(),
                        "samplerate": w.getframerate(),
                        "frames": w.getnframes(),
                        "sampwidth": w.getsampwidth(),
                        "duration_seconds": w.getnframes() / w.getframerate() if w.getframerate() else 0,
                    }
                )
        except Exception as exc:
            # Fall back to a lightweight RIFF header check for formats wave.open
            # does not support (e.g. IEEE float, format tag 3).
            try:
                header = p.read_bytes()[:12]
                if header[:4] == b"RIFF" and header[8:12] == b"WAVE":
                    result.update({"valid": True, "note": f"RIFF/WAVE header OK; wave.open could not parse: {exc}"})
                else:
                    result.update({"valid": False, "reason": str(exc)})
            except Exception as exc2:  # noqa: BLE001
                result.update({"valid": False, "reason": str(exc2)})
    else:
        result.update({"valid": "unverified", "note": "Format-specific validation not implemented; file is non-empty."})
    return result