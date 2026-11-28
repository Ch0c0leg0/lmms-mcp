import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from lmms_mcp.settings import load_settings


def test_config_loading():
    settings = load_settings(ROOT / "config" / "default.json")
    assert Path(settings.lmms_executable).exists()
    assert settings.logging_level == "INFO"
    assert settings.is_path_authorized(ROOT / "config" / "default.json") is False
    assert settings.is_path_authorized(Path(settings.working_directory) / "x.mmpz") is True


def test_invalid_logging_level():
    import tempfile, json

    data = {"lmms_executable": str(Path(os.environ.get("LMMS_EXE", "C:/Windows/System32/cmd.exe"))), 
            "working_directory": str(ROOT), "authorized_project_directories": [str(ROOT)],
            "backup_directory": str(ROOT), "default_export_directory": str(ROOT),
            "logging_level": "NOPE"}
    # Use cmd.exe as existing executable to satisfy validation
    data["lmms_executable"] = "C:\\Windows\\System32\\cmd.exe"
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(data, f)
        path = f.name
    try:
        try:
            load_settings(path)
            raised = False
        except Exception:
            raised = True
        assert raised
    finally:
        os.unlink(path)