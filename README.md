# LMMS OpenCode MCP

MCP server for controlling LMMS via project files, CLI, and automation. Exposes 82 tools covering projects, tracks, instruments, effects, patterns, notes, arrangement, rendering, audio/MIDI settings, and GUI automation.

## Requirements

- Python 3.11+
- LMMS 1.2.2+ installed
- OpenCode (or any MCP client)

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/lmms-opencode-mcp.git
cd lmms-opencode-mcp
```

### 2. Create a virtual environment and install dependencies

**Windows (PowerShell):**
```powershell
.\scripts\create_venv.ps1
.\scripts\install.ps1
```

**Manual:**
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -e .
```

### 3. Configure

Edit `config/default.json` to point to your LMMS installation:

```json
{
  "lmms_executable": "C:\\Path\\To\\LMMS\\lmms.exe",
  "working_directory": "C:\\Path\\To\\LMMS\\Projects",
  "authorized_project_directories": [
    "C:\\Path\\To\\LMMS\\Projects"
  ],
  "backup_directory": "C:\\Path\\To\\Backups",
  "default_export_directory": "C:\\Path\\To\\Exports",
  "logging_level": "INFO",
  "safety": {
    "allow_gui_automation": false,
    "allow_project_writes": true,
    "allow_rendering": true,
    "require_project_backups": true
  },
  "gui_automation": { "enabled": false },
  "native_bridge": { "enabled": false, "endpoint": null }
}
```

### 4. Register with OpenCode

Add to `~/.config/opencode/opencode.json` (or your OpenCode config):

```json
{
  "mcp": {
    "servers": {
      "lmms": {
        "type": "local",
        "command": [
          "C:\\Path\\To\\lmms-opencode-mcp\\.venv\\Scripts\\python.exe",
          "-m", "lmms_mcp",
          "--config", "C:\\Path\\To\\lmms-opencode-mcp\\config\\default.json"
        ],
        "cwd": "C:\\Path\\To\\lmms-opencode-mcp",
        "environment": {
          "PYTHONPATH": "C:\\Path\\To\\lmms-opencode-mcp\\src"
        },
        "protocol": "2026-07-28"
      }
    }
  }
}
```

### 5. Run tests

```bash
.\scripts\run_tests.ps1
# or
python -m pytest -q
```

### 6. Start the server (optional, for manual testing)

```powershell
.\scripts\start_server.ps1
```

## Features

- **Projects**: list, inspect, validate, copy, settings (BPM, time signature, master)
- **Tracks**: add/remove/rename, settings (mute, solo, volume, pan, pitch)
- **Instruments**: 18 discovered, presets (load/save), parameters
- **Effects**: 21 discovered, add/remove, parameters
- **Patterns & Notes**: create, duplicate, add/edit/replace/remove/transpose notes, arrange in timeline
- **Automation**: create automation patterns with points
- **Rendering**: project or per-track audio export (wav/flac/ogg/mp3), MIDI import
- **Music theory**: chords, scales, pitch/timing conversion
- **GUI**: window management, shortcuts (best-effort)
- **Diagnostics**: status, capabilities, diagnostics, server info

## License

MIT
"