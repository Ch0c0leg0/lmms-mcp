"""Audio, MIDI, rendering, and export MCP tools."""

from __future__ import annotations

import subprocess
import wave
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import LMMSMCPPermissionError, LMMSRuntimeError, ValidationError
from ..project import bundle as bundle_ops
from ..project import hydrogen as hydrogen_ops
from ..project import midi as midi_ops
from ..project.engine import ProjectEngine
from ..project.safety import is_lmms_running


_FORMATS = {"wav", "flac", "ogg", "mp3"}
_INTERPOLATIONS = {"linear", "sincfastest", "sincmedium", "sincbest"}
_MODES = {"s", "j", "m"}
_OVERSAMPLING = {"1", "2", "4", "8"}


def _lmms(settings) -> str:
    return settings.lmms_executable


def _run(settings, args: list[str], timeout: int = 300) -> dict:
    try:
        proc = subprocess.run([_lmms(settings)] + args, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise LMMSRuntimeError(f"LMMS command timed out after {timeout}s: {' '.join(args)}") from exc
    except OSError as exc:
        raise LMMSRuntimeError(f"Could not start LMMS: {exc}") from exc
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
        tmp_path.unlink(missing_ok=True)
        raise LMMSRuntimeError(f"Cannot write {p}: configuration file is locked") from last_exc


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
        return {
            "ok": True,
            "note": (
                "LMMS is running; it may overwrite .lmmsrc.xml on exit. "
                "Restart LMMS for this setting to take effect reliably."
            )
            if is_lmms_running()
            else None,
        }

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
        return {
            "ok": True,
            "mididev": mididev,
            "note": (
                "LMMS is running; it may overwrite .lmmsrc.xml on exit. "
                "Restart LMMS for this setting to take effect reliably."
            )
            if is_lmms_running()
            else None,
        }

    @mcp.tool(name="lmms_import_midi", description="Import a Standard MIDI File into a new LMMS project.")
    def lmms_import_midi(input_path: str, output_path: str | None = None, exit_after: bool = True) -> dict:
        source = settings.require_path(input_path, "MIDI import")
        target = _render_output(output_path) if output_path else None
        return midi_ops.import_midi(source, target)

    @mcp.tool(name="lmms_export_midi_if_supported", description="MIDI export capability check.")
    def lmms_export_midi_if_supported() -> dict:
        return {"supported": True, "implementation": "built-in Standard MIDI File writer (project notes -> Type 1 SMF)", "cli_export_available": False}

    @mcp.tool(name="lmms_export_midi", description="Export project notes to a Standard MIDI File (.mid).")
    def lmms_export_midi(project_path: str, output_path: str, track_names: list[str] | None = None) -> dict:
        settings.require_path(project_path, "MIDI export")
        target = _render_output(output_path)
        engine = ProjectEngine.load(project_path)
        return midi_ops.export_midi(engine, target, track_names=track_names)

    def _render_output(path: str) -> Path:
        target = Path(path).expanduser().resolve(strict=False)
        allowed = [Path(d) for d in settings.authorized_project_directories]
        allowed.append(Path(settings.default_export_directory))
        for directory in allowed:
            try:
                target.relative_to(directory)
                return target
            except ValueError:
                continue
        raise LMMSMCPPermissionError(f"Render path not authorized: {path}")

    def _validate_render_options(format: str, interpolation: str, mode: str, oversampling: int, samplerate: int) -> None:
        if format.lower() not in _FORMATS:
            raise ValidationError(f"Unsupported format: {format} (expected one of {sorted(_FORMATS)})")
        if interpolation not in _INTERPOLATIONS:
            raise ValidationError(f"Unsupported interpolation: {interpolation} (expected one of {sorted(_INTERPOLATIONS)})")
        if mode not in _MODES:
            raise ValidationError(f"Unsupported stereo mode: {mode} (expected s, j or m)")
        if str(oversampling) not in _OVERSAMPLING:
            raise ValidationError(f"Unsupported oversampling: {oversampling} (expected 1, 2, 4 or 8)")
        if not 44100 <= samplerate <= 192000:
            raise ValidationError(f"samplerate out of range (44100-192000): {samplerate}")

    @mcp.tool(name="lmms_render_audio", description="Render a project to audio using LMMS CLI with all CLI options.")
    def lmms_render_audio(project_path: str, output_path: str, format: str = "wav", bitrate: int = 160, samplerate: int = 44100, float_depth: bool = False, loop: bool = False, interpolation: str = "sincbest", mode: str = "j", oversampling: int = 2, profile_path: str | None = None) -> dict:
        settings.require_render()
        settings.require_path(project_path, "render project")
        target = _render_output(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        _validate_render_options(format, interpolation, mode, oversampling, samplerate)
        args = ["render", project_path, "-o", str(target), "-f", format, "-b", str(bitrate), "-s", str(samplerate), "-i", interpolation, "-m", mode, "-x", str(oversampling)]
        if float_depth:
            args.append("-a")
        if loop:
            args.append("-l")
        if profile_path:
            args += ["-p", str(_render_output(profile_path))]
        res = _run(settings, args, timeout=600)
        if res["returncode"] != 0:
            raise LMMSRuntimeError(f"LMMS render failed (exit code {res['returncode']}): {res['stderr'].strip()}")
        validation = _validate_audio(str(target), format)
        if not validation.get("valid"):
            raise LMMSRuntimeError(f"Rendered output failed validation: {validation}")
        return {"render": res, "validation": validation, "options": {"format": format, "samplerate": samplerate, "interpolation": interpolation, "mode": mode, "oversampling": oversampling, "float_depth": float_depth, "loop": loop}}

    @mcp.tool(name="lmms_render_tracks", description="Render each track to a separate audio file.")
    def lmms_render_tracks(project_path: str, output_dir: str, format: str = "wav", bitrate: int = 160, samplerate: int = 44100, interpolation: str = "sincbest", mode: str = "j", oversampling: int = 2, float_depth: bool = False, loop: bool = False) -> dict:
        settings.require_render()
        settings.require_path(project_path, "render project")
        target_dir = _render_output(output_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        _validate_render_options(format, interpolation, mode, oversampling, samplerate)
        args = ["rendertracks", project_path, "-o", str(target_dir), "-f", format, "-b", str(bitrate), "-s", str(samplerate), "-i", interpolation, "-m", mode, "-x", str(oversampling)]
        if float_depth:
            args.append("-a")
        if loop:
            args.append("-l")
        res = _run(settings, args, timeout=600)
        outputs = sorted(str(p) for p in target_dir.iterdir() if p.is_file()) if target_dir.exists() else []
        return {"render": res, "output_dir": str(target_dir), "outputs": outputs}

    @mcp.tool(name="lmms_dump_project_xml", description="Dump a .mmpz project to plain XML using the LMMS CLI.")
    def lmms_dump_project_xml(project_path: str) -> dict:
        settings.require_path(project_path, "dump project")
        res = _run(settings, ["dump", project_path], timeout=120)
        return {"returncode": res["returncode"], "xml": res["stdout"], "stderr": res["stderr"]}

    @mcp.tool(name="lmms_upgrade_project", description="Upgrade an older project file to the current LMMS format.")
    def lmms_upgrade_project(input_path: str, output_path: str | None = None) -> dict:
        settings.require_path(input_path, "upgrade project")
        args = ["upgrade", input_path]
        if output_path:
            out = _render_output(output_path)
            out.parent.mkdir(parents=True, exist_ok=True)
            args.append(str(out))
        res = _run(settings, args, timeout=120)
        return {"returncode": res["returncode"], "xml": res["stdout"], "stderr": res["stderr"], "output_path": output_path}

    @mcp.tool(name="lmms_import_hydrogen", description="Import a Hydrogen pattern file into a new LMMS project.")
    def lmms_import_hydrogen(input_path: str, output_path: str | None = None, exit_after: bool = True) -> dict:
        source = settings.require_path(input_path, "Hydrogen import")
        target = _render_output(output_path) if output_path else None
        return hydrogen_ops.import_hydrogen(source, target)

    @mcp.tool(name="lmms_make_project_bundle", description="Project bundle capability check.")
    def lmms_make_project_bundle() -> dict:
        return {"supported": True, "implementation": "built-in sample copier; LMMS 1.2.2 CLI has no makebundle action"}

    @mcp.tool(name="lmms_bundle_project", description="Copy a project and all its external samples into one portable directory.")
    def lmms_bundle_project(project_path: str, output_path: str, sample_dir_name: str = "samples") -> dict:
        settings.require_path(project_path, "project bundling")
        target = _render_output(output_path)
        if target.suffix.lower() not in {".mmp", ".mmpz"}:
            raise ValidationError("Bundle output must be a .mmp or .mmpz project path")
        engine = ProjectEngine.load(project_path)
        lmms_samples = Path(settings.lmms_executable).resolve().parent / "data" / "samples"
        return bundle_ops.bundle_project(
            engine, target, sample_dir_name=sample_dir_name, search_roots=[lmms_samples]
        )

    @mcp.tool(name="lmms_validate_audio", description="Validate an audio output file.")
    def lmms_validate_audio(path: str) -> dict:
        target = _render_output(path)
        return _validate_audio(str(target), target.suffix.lstrip("."))

    @mcp.tool(
        name="lmms_analyze_audio",
        description="Analyze a rendered WAV objectively: levels, dynamic range, silence, clipping and rough BPM.",
    )
    def lmms_analyze_audio(path: str, max_seconds: float = 60.0) -> dict:
        """Analyze PCM or IEEE-float WAV without third-party audio libraries."""
        from ..audio.analysis import analyze_wav

        target = _render_output(path)
        return analyze_wav(str(target), max_seconds=max_seconds)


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
                with p.open("rb") as fh:
                    header = fh.read(12)
                if header[:4] == b"RIFF" and header[8:12] == b"WAVE":
                    result.update({"valid": True, "note": f"RIFF/WAVE header OK; wave.open could not parse: {exc}"})
                else:
                    result.update({"valid": False, "reason": str(exc)})
            except Exception as exc2:  # noqa: BLE001
                result.update({"valid": False, "reason": str(exc2)})
    else:
        result.update({"valid": "unverified", "note": "Format-specific validation not implemented; file is non-empty."})
    return result