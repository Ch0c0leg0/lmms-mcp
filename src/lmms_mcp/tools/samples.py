"""Sample library, sample track and clip MCP tools."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import LMMSMCPPermissionError, ProjectError, ValidationError
from ..music import samples as sample_ops
from ..project.engine import ProjectEngine
from ..project.safety import is_file_in_use
from ..project.transactions import ProjectTransaction


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    settings = ctx.settings
    lmms_root = Path(settings.lmms_executable).resolve().parent

    def _roots() -> list[Path]:
        roots = [Path(p).resolve() for p in settings.authorized_project_directories]
        roots.extend([lmms_root, Path(settings.working_directory).resolve()])
        return roots

    def _validate_sample(src: str) -> str:
        if src.startswith("data:/"):
            target = (lmms_root / "data" / src[len("data:/") :]).resolve()
            if not target.exists():
                raise ValidationError(f"LMMS resource not found: {src}")
            return src
        path = Path(src).expanduser().resolve(strict=False)
        if not path.exists():
            # Accept bare names such as "kick04.ogg" or "drums/kick04.ogg"
            # from the bundled LMMS sample library.
            data_root = lmms_root / "data"
            samples_root = data_root / "samples"
            probe = (samples_root / src).resolve()
            if probe.is_file() and probe.is_relative_to(samples_root):
                return "data:/" + probe.relative_to(data_root).as_posix()
            matches = [path for path in samples_root.rglob(Path(src).name) if path.is_file()]
            if matches:
                return "data:/" + sorted(matches)[0].relative_to(data_root).as_posix()
            raise ValidationError(f"Sample file not found: {src}")
        for root in _roots():
            try:
                path.relative_to(root)
                return str(path)
            except ValueError:
                continue
        raise LMMSMCPPermissionError(f"Sample path not authorized: {src}")

    def _write(project_path: str, dry_run: bool, change: Callable[[ProjectEngine], Any], success: dict[str, Any]) -> dict[str, Any]:
        settings.require_path(project_path, "project")
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use by another process; refusing to modify")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        result: dict[str, Any] = {}

        def apply(engine: ProjectEngine) -> None:
            result.update(change(engine))

        tx.begin()
        tx.add_change(apply)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, **success, **result}

    @mcp.tool(name="lmms_list_samples", description="List bundled and user samples (ogg/wav/flac/ds).")
    def lmms_list_samples(folder: str | None = None, limit: int = 500) -> dict:
        roots = [lmms_root / "data" / "samples", Path(settings.working_directory) / "samples"]
        found: list[dict[str, str]] = []
        seen: set[str] = set()
        extensions = {".ogg", ".wav", ".flac", ".ds", ".mp3"}
        for root in roots:
            if not root.exists():
                continue
            for path in sorted(root.rglob("*")):
                if not path.is_file() or path.suffix.lower() not in extensions:
                    continue
                rel = path.relative_to(root).as_posix()
                if folder and not (rel.startswith(folder) or folder.lower() in rel.lower()):
                    continue
                resource = f"data:/samples/{rel}" if root == lmms_root / "data" / "samples" else str(path)
                key = resource.lower()
                if key in seen:
                    continue
                seen.add(key)
                found.append({"resource": resource, "path": str(path)})
                if len(found) >= limit:
                    return {"samples": found, "count": len(found), "truncated": True}
        return {"samples": found, "count": len(found), "truncated": False}

    @mcp.tool(name="lmms_add_sample_track", description="Add a sample track to a project.")
    def lmms_add_sample_track(project_path: str, name: str, volume: float = 100.0, pan: float = 0.0, muted: bool = False, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: sample_ops.add_sample_track(engine, name, volume=volume, pan=pan, muted=muted),
            {"name": name},
        )

    @mcp.tool(name="lmms_get_sample_clips", description="List sample clips on a track or in the whole project.")
    def lmms_get_sample_clips(project_path: str, track: Any | None = None) -> dict:
        settings.require_path(project_path, "project")
        engine = ProjectEngine.load(project_path)
        return {"clips": sample_ops.list_clips(engine, track)}

    @mcp.tool(name="lmms_add_sample_clip", description="Place a sample clip on a sample track.")
    def lmms_add_sample_clip(project_path: str, track: Any, src: str, position_ticks: int = 0, length_ticks: int | None = None, offset_ticks: int = 0, volume: float | None = None, reversed: bool = False, name: str | None = None, dry_run: bool = False) -> dict:
        validated = _validate_sample(src)
        return _write(
            project_path,
            dry_run,
            lambda engine: sample_ops.add_clip(
                engine, track, validated,
                position_ticks=position_ticks, length_ticks=length_ticks, offset_ticks=offset_ticks,
                volume=volume, reversed=reversed, name=name,
            ),
            {"src": validated},
        )

    @mcp.tool(name="lmms_set_sample_clip", description="Edit sample clip properties (src, pos, len, offset, loop, volume...).")
    def lmms_set_sample_clip(project_path: str, track: Any, clip_index: int, updates: dict[str, Any], dry_run: bool = False) -> dict:
        aliases = {"volume": "vol", "offset": "off", "length": "len", "position": "pos", "loop": "looped"}
        normalized = {aliases.get(key, key): value for key, value in updates.items()}
        if "src" in normalized:
            normalized["src"] = _validate_sample(str(normalized["src"]))
        return _write(
            project_path,
            dry_run,
            lambda engine: sample_ops.set_clip(engine, track, clip_index, normalized),
            {"track": track, "clip_index": clip_index},
        )

    @mcp.tool(name="lmms_remove_sample_clip", description="Remove a clip from a sample track.")
    def lmms_remove_sample_clip(project_path: str, track: Any, clip_index: int, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: {"removed": sample_ops.remove_clip(engine, track, clip_index)},
            {"track": track, "clip_index": clip_index},
        )

    @mcp.tool(name="lmms_set_sample_track", description="Change a sample track's name, volume, pan, mute or solo state.")
    def lmms_set_sample_track(project_path: str, track: Any, name: str | None = None, volume: float | None = None, pan: float | None = None, muted: bool | None = None, solo: bool | None = None, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: sample_ops.set_sample_track(engine, track, name=name, volume=volume, pan=pan, muted=muted, solo=solo),
            {"track": track},
        )
