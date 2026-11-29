# LMMS OpenCode MCP

> ⚠️ **Ce projet a été entièrement généré par une IA (intelligence artificielle).** Il peut donc contenir des bugs, des comportements inattendus ou des limitations. Utilisez-le avec précaution et n'hésitez pas à signaler tout problème via les [Issues GitHub](https://github.com/Ch0c0leg0/lmms-mcp/issues). Les contributions sont bienvenues !

MCP server for controlling LMMS through project files, the LMMS CLI and automation. **Version 1.2.5 exposes 130 tools** covering projects, tracks, instruments, effects, patterns, notes, arrangement, controllers, mixer, samples, automation, rendering, objective audio analysis, MIDI/Hydrogen import, MIDI export, project bundling and GUI automation.

## Requirements

- Python 3.11+ (tested with Python 3.14)
- LMMS 1.2.2+ installed (tested with LMMS 1.2.2 / Qt 5.4.2)
- OpenCode 2.4.2+ or another MCP client supporting protocol `2026-07-28`

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Ch0c0leg0/lmms-mcp.git
cd lmms-mcp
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

### 3. Configure `config/default.json`

Set at least:

- `lmms_executable`: full path to `lmms.exe`
- `lmms_source_root` (optional): path to an LMMS source checkout, used to discover plugin parameter names. Can also be set with `LMMS_SOURCE_ROOT`. Without it, portable layouts next to `lmms.exe` are probed automatically.
- `working_directory`: your main LMMS project directory
- `authorized_project_directories`: every directory the server may read/write
- `default_export_directory`: where renders, MIDI exports and bundles are written

Example:

```json
{
  "lmms_executable": "C:\\Path\\To\\LMMS\\lmms.exe",
  "working_directory": "C:\\Path\\To\\Projects",
  "authorized_project_directories": ["C:\\Path\\To\\Projects"],
  "default_export_directory": "C:\\Path\\To\\Exports"
}
```

`config/default.json` ships with GUI automation enabled for full compatibility. Set `safety.allow_gui_automation` and `gui_automation.enabled` to `false` if you do not want the server to drive the LMMS window. Project writes are backed up by default (`safety.require_project_backups: true`).

### 4. Register with OpenCode

Add this to `~/.config/opencode/opencode.json` (adapt all paths):

```json
{
  "mcp": {
    "servers": {
      "lmms": {
        "type": "local",
        "command": [
          "C:\\Path\\To\\lmms-mcp\\.venv\\Scripts\\python.exe",
          "-m",
          "lmms_mcp",
          "--config",
          "C:\\Path\\To\\lmms-mcp\\config\\default.json"
        ],
        "cwd": "C:\\Path\\To\\lmms-mcp",
        "environment": {
          "PYTHONPATH": "C:\\Path\\To\\lmms-mcp\\src"
        },
        "timeout": {
          "startup": 60000,
          "catalog": 60000,
          "execution": 600000
        },
        "protocol": "2026-07-28"
      }
    }
  }
}
```

Then reload OpenCode and check the connection:

```powershell
opencode-cli.exe reload
opencode-cli.exe mcp list
```

You should see `✓ lmms connected`.

### 5. Run tests

```powershell
.\scripts\run_tests.ps1
# or
.\.venv\Scripts\python.exe -m pytest -q
```

The suite contains 35 automated tests, including regression tests for MIDI, Hydrogen, samples, bundles, controllers, effects, automation, instrument parameter discovery, WAV analysis and Windows GUI focus handling.

## Features

- **Projects**: list, inspect, validate, copy, settings (BPM, time signature, master), transactional changes (`set_project_settings`, `set_track_settings`, `set_instrument_parameters`, `set_effect_parameters`, `set_pattern_properties`, `add_notes`, `rename_track`, `set_plugin_raw_xml` for opaque plugins), undo
- **Tracks**: add/remove/rename, settings (mute, solo, volume, pan, pitch), track routing
- **Instruments**: 17 discovered instruments, `lmms_set_track_instrument` swaps a plugin while keeping notes/clips, presets (load/save), deep parameter read/write (nested envelopes, arpeggiator, aliases such as `cutoff`/`drive`)
- **Effects**: 21 discovered effects, add/remove, deep parameters with aliases and dotted paths
- **Patterns & Notes**: create, duplicate, copy, add/edit/replace/remove/transpose notes, arrange in timeline
- **Automation**: automation patterns, points and controller connections
- **Controllers**: LFO/MIDI/Peak controllers, controllable parameter discovery, connect/disconnect
- **Mixer**: FX channels, routing, channel settings
- **Samples**: sample tracks, clips, references, bundled/user sample discovery, portable bundles
- **Rendering**: project or per-track audio export (wav/flac/ogg/mp3), float-depth WAV, configurable interpolation/oversampling
- **Audio analysis**: `lmms_analyze_audio` reports peak/RMS in dBFS, DC offset, silence and clipping ratios, and a rough BPM estimate from PCM or IEEE-float WAV files (no third-party audio dependencies)
- **Import/export**: built-in Standard MIDI File reader/writer, built-in Hydrogen XML importer, portable project bundles
- **Music theory**: chords, scales, pitch/timing conversion
- **GUI**: window management, shortcuts and best-effort automation
- **Diagnostics**: status, capabilities, diagnostics, server info, feature registry

## Implementation notes

- LMMS 1.2.2 CLI has no MIDI export action and no `makebundle` command. MIDI export, MIDI import, Hydrogen import and portable bundles are implemented directly by the MCP server.
- LMMS CLI `--import ... -e` can hang on a modal soundfont dialog, so MIDI/Hydrogen import does not rely on that path.
- `.mmpz` files are Qt qCompress containers (4-byte big-endian size + zlib), not ZIP archives. The server handles both `.mmp` and `.mmpz`.
- Controller links use LMMS XML semantics: a sibling `<connection>` with a model-named child targeting a locator such as `/lmms-project/song/trackcontainer/track[1]/instrumenttrack@vol`.
- Plugin parameter names are discovered from the LMMS C++ sources when `lmms-source/` sits next to the portable LMMS install. `lmms_set_instrument_parameters` and `lmms_set_effect_parameters` accept dotted paths (`eldata.elvol.att`) and friendly aliases (`cutoff`, `drive`, `feedback`). Parameter changes were verified to alter the rendered audio.
- GUI controls in LMMS 1.2.2 (Qt 5.4.2) are not exposed through UI Automation. GUI window/shortcut tools are best-effort; control-level GUI tools remain stubs. The native C++/Qt control bridge is not implemented.

## Release notes

See [CHANGELOG.md](CHANGELOG.md) and the [v1.2.5 release](https://github.com/Ch0c0leg0/lmms-mcp/releases/tag/v1.2.5).

## Contributing

Les contributions sont bienvenues ! Pour ajouter une modification :

1. Fork le dépôt sur GitHub.
2. Crée une branche : `git checkout -b feature/ma-feature`
3. Commit et push : `git commit -m "..." && git push origin feature/ma-feature`
4. Ouvre une **Pull Request** sur GitHub.

Pour devenir collaborateur (accès en écriture) : le propriétaire du repo va dans **Settings → Collaborators → Add people** et invite ton nom d'utilisateur GitHub.

## Disclaimer

Ce projet est généré par IA. Il peut contenir des bugs ou des comportements inattendus. Utilisez-le à vos risques et périls. Les rapports de bugs et les PR sont encouragés.

## License

MIT
