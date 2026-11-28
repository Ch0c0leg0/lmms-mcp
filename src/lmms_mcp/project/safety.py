"""Safety helpers for project access."""

from __future__ import annotations

import os
from pathlib import Path

try:
    import psutil
except Exception:  # pragma: no cover
    psutil = None


def is_file_in_use(path: str | Path) -> bool:
    path = Path(path).resolve()
    if not path.exists():
        return False
    # Fast check: attempt to rename the file onto itself. On Windows this
    # raises PermissionError/OSError when another process holds the file open.
    try:
        os.rename(str(path), str(path))
        return False
    except (PermissionError, OSError):
        return True
    except Exception:  # noqa: BLE001
        # Fall back to a bounded psutil scan only if rename check is inconclusive.
        if psutil is None:
            return False
        try:
            for proc in psutil.process_iter(["pid", "name"]):
                try:
                    for f in proc.open_files():
                        try:
                            if Path(f.path).resolve() == path:
                                return True
                        except Exception:  # noqa: BLE001
                            continue
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, psutil.Error, OSError):
                    continue
                except Exception:  # noqa: BLE001
                    continue
        except Exception:  # noqa: BLE001
            return False
        return False


def is_lmms_running() -> bool:
    if psutil is None:
        return False
    try:
        for proc in psutil.process_iter(["name"]):
            try:
                name = proc.info.get("name") or ""
                if name.lower().startswith("lmms"):
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, psutil.Error, OSError):
                continue
            except Exception:  # noqa: BLE001
                continue
    except Exception:  # noqa: BLE001
        return False
    return False