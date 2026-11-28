"""LMMS project format detection and (de)compression."""

from __future__ import annotations

import hashlib
import struct
import zlib
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from lxml import etree


class ProjectFormat(str, Enum):
    MMP = "mmp"
    MMPZ = "mmpz"
    UNKNOWN = "unknown"


@dataclass
class ProjectDocument:
    path: Path
    format: ProjectFormat
    raw_bytes: bytes
    xml_bytes: bytes
    tree: etree._ElementTree
    root: etree._Element
    sha256: str


def detect_format(path: str | Path) -> ProjectFormat:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".mmp":
        return ProjectFormat.MMP
    if suffix == ".mmpz":
        return ProjectFormat.MMPZ
    # Sniff
    data = path.read_bytes()[:4]
    if data[:4] == b"<?xm":
        return ProjectFormat.MMP
    # qCompress header: 4-byte size + zlib
    try:
        import zlib as _z

        _z.decompress(data[4:])
        return ProjectFormat.MMPZ
    except Exception:
        return ProjectFormat.UNKNOWN


def _decompress_mmpz(data: bytes) -> bytes:
    if len(data) < 4:
        raise ValueError("Truncated MMPZ file")
    size = struct.unpack(">I", data[:4])[0]
    xml = zlib.decompress(data[4:])
    if len(xml) != size:
        raise ValueError(f"Decompressed size mismatch: expected {size}, got {len(xml)}")
    return xml


def _compress_mmpz(xml_bytes: bytes) -> bytes:
    size = len(xml_bytes)
    compressed = zlib.compress(xml_bytes)
    return struct.pack(">I", size) + compressed


def load_document(path: str | Path) -> ProjectDocument:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Project file not found: {path}")
    raw = path.read_bytes()
    fmt = detect_format(path)
    if fmt == ProjectFormat.MMPZ:
        xml_bytes = _decompress_mmpz(raw)
    elif fmt == ProjectFormat.MMP:
        xml_bytes = raw
    else:
        raise ValueError(f"Unsupported or unknown project format: {path}")

    parser = etree.XMLParser(remove_blank_text=False, recover=False)
    tree = etree.fromstring(xml_bytes, parser=parser)
    # Wrap in ElementTree
    et = tree.getroottree() if hasattr(tree, "getroottree") else etree.ElementTree(tree)
    root = et.getroot()
    sha = hashlib.sha256(raw).hexdigest()
    return ProjectDocument(
        path=path,
        format=fmt,
        raw_bytes=raw,
        xml_bytes=xml_bytes,
        tree=et,
        root=root,
        sha256=sha,
    )


def serialize_document(doc: ProjectDocument, pretty: bool = False) -> bytes:
    # Preserve doctype
    xml = etree.tostring(
        doc.tree,
        xml_declaration=True,
        encoding="UTF-8",
        doctype="<!DOCTYPE lmms-project>",
        pretty_print=pretty,
    )
    return xml


def save_document(
    doc: ProjectDocument,
    destination: str | Path,
    *,
    create_backup: bool = True,
    backup_dir: Path | None = None,
) -> Path:
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    # Create backup if requested and destination exists
    if create_backup and destination.exists():
        import datetime
        import shutil

        backup_dir = backup_dir or destination.parent
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup_path = backup_dir / f"{destination.name}.{stamp}.bak"
        counter = 0
        while backup_path.exists():
            counter += 1
            backup_path = backup_dir / f"{destination.name}.{stamp}_{counter}.bak"
        shutil.copy2(destination, backup_path)

    xml_bytes = serialize_document(doc)
    if doc.format == ProjectFormat.MMPZ:
        out_bytes = _compress_mmpz(xml_bytes)
    else:
        out_bytes = xml_bytes

    # Atomic write with an unpredictable temporary name in the same directory.
    import os
    import tempfile
    import time

    fd, tmp_name = tempfile.mkstemp(prefix=".lmms_mcp_", dir=str(destination.parent))
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        tmp.write_bytes(out_bytes)
        with open(tmp, "r+b") as f:
            os.fsync(f.fileno())
        # Retry replace to handle transient Windows locks.
        last_exc: OSError | None = None
        for _ in range(20):
            try:
                tmp.replace(destination)
                last_exc = None
                break
            except PermissionError as exc:
                last_exc = exc
                time.sleep(0.1)
        if last_exc is not None:
            raise PermissionError(f"Cannot write {destination}: file is locked by another process") from last_exc
    finally:
        tmp.unlink(missing_ok=True)
    return destination


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()