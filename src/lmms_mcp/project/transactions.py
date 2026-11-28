"""Project transaction engine with backup, validation, and atomic commit."""

from __future__ import annotations

import hashlib
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .engine import ProjectEngine
from .formats import load_document, save_document, sha256_file, serialize_document
from ..core.errors import ProjectError, ValidationError


@dataclass
class ProjectTransaction:
    source_path: Path
    backup_dir: Path | None = None
    dry_run: bool = False
    _original_hash: str = ""
    _engine: ProjectEngine | None = None
    _backup_path: Path | None = None
    _working_path: Path | None = None
    _changes: list[Callable[[ProjectEngine], None]] = field(default_factory=list)

    def begin(self) -> ProjectEngine:
        if not self.source_path.exists():
            raise ProjectError(f"Source project not found: {self.source_path}")
        self._original_hash = sha256_file(self.source_path)
        # backup
        if self.backup_dir is None:
            self.backup_dir = self.source_path.parent
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        import datetime

        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        self._backup_path = self.backup_dir / f"{self.source_path.name}.{stamp}.bak"
        if not self.dry_run:
            shutil.copy2(self.source_path, self._backup_path)
        self._engine = ProjectEngine.load(self.source_path)
        return self._engine

    @property
    def engine(self) -> ProjectEngine:
        if self._engine is None:
            raise ProjectError("Transaction not begun")
        return self._engine

    def add_change(self, change: Callable[[ProjectEngine], None]) -> None:
        self._changes.append(change)

    def apply_changes(self) -> None:
        for change in self._changes:
            change(self.engine)

    def validate(self) -> None:
        # structural check: parse serialized XML
        try:
            from lxml import etree

            xml = serialize_document(self.engine.document)
            etree.fromstring(xml)
        except Exception as exc:
            raise ValidationError(f"Serialized project is not valid XML: {exc}")

    def commit(self, destination: str | Path | None = None) -> Path:
        if self._engine is None:
            raise ProjectError("Transaction not begun")
        # concurrent modification check
        current_hash = sha256_file(self.source_path)
        if current_hash != self._original_hash:
            raise ProjectError("Source project changed since transaction began")

        self.apply_changes()
        self.validate()

        dest = Path(destination) if destination else self.source_path

        if self.dry_run:
            # serialize to temp only
            tmp = Path(tempfile.mkstemp(prefix="lmms_dryrun_")[1])
            xml = serialize_document(self.engine.document)
            if self.engine.document.format.value == "mmpz":
                from .formats import _compress_mmpz

                tmp.write_bytes(_compress_mmpz(xml))
            else:
                tmp.write_bytes(xml)
            return tmp

        # write to temp then replace
        tmp_dir = dest.parent
        tmp_dir.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".lmms_tmp_", dir=str(tmp_dir))
        import os
        os.close(fd)
        tmp_path = Path(tmp_name)
        try:
            xml = serialize_document(self.engine.document)
            if self.engine.document.format.value == "mmpz":
                from .formats import _compress_mmpz

                tmp_path.write_bytes(_compress_mmpz(xml))
            else:
                tmp_path.write_bytes(xml)
            # fsync
            import os

            with open(tmp_path, "r+b") as f:
                os.fsync(f.fileno())
            import time, os
            last_exc = None
            for _ in range(20):
                try:
                    tmp_path.replace(dest)
                    last_exc = None
                    break
                except PermissionError as exc:
                    last_exc = exc
                    time.sleep(0.1)
            if last_exc is not None:
                # Fallback: remove then replace
                try:
                    if dest.exists():
                        os.remove(dest)
                    tmp_path.replace(dest)
                    last_exc = None
                except PermissionError as exc:
                    last_exc = exc
            if last_exc is not None:
                raise last_exc
        finally:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
        return dest

    def rollback(self) -> None:
        if self._backup_path and self._backup_path.exists() and not self.dry_run:
            shutil.copy2(self._backup_path, self.source_path)