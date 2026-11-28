# LMMS OpenCode MCP

> ⚠️ **Ce projet a été entièrement généré par une IA (intelligence artificielle).** Il peut donc contenir des bugs, des comportements inattendus ou des limitations. Utilisez-le avec précaution et n'hésitez pas à signaler tout problème via les Issues GitHub. Les contributions sont les bienvenues !

MCP server for controlling LMMS via project files, CLI, and automation. Exposes 82 tools covering projects, tracks, instruments, effects, patterns, notes, arrangement, rendering, audio/MIDI settings, and GUI automation.

## Requirements

- Python 3.11+
- LMMS 1.2.2+ installed (tested with 1.2.2; other 1.2.x versions may work)
- OpenCode (or any MCP client)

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

### 3. Configure

Edit `config/default.json` to point to your LMMS installation.

### 4. Register with OpenCode

Add to `~/.config/opencode/opencode.json` (see config example in repo).

### 5. Run tests

```bash
.\scripts\run_tests.ps1
# or
python -m pytest -q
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

## Contributing

Les contributions sont les bienvenues ! Pour ajouter un contributeur :

1. **Fork** le dépôt sur GitHub.
2. Crée une branche pour ta modification : `git checkout -b feature/ma-feature`
3. Commit et push : `git commit -m "..." && git push origin feature/ma-feature`
4. Ouvre une **Pull Request** sur GitHub.

Pour devenir **collaborateur** (accès en écriture) :
- Le propriétaire du repo va dans **Settings → Collaborators → Add people** et invite ton nom d'utilisateur GitHub.
- Tu recevras une invitation par email/notification GitHub.

## Disclaimer

Ce projet est généré par IA. Il peut contenir des bugs ou des comportements inattendus. Utilisez-le à vos risques et périls. Les rapports de bugs et les PR sont encouragés.

## License

MIT
"