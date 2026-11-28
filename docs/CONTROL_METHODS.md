# LMMS Control Methods

## 1. Method A — Native Project-File Editing (Recommended Primary)

### Description
Read and write LMMS projects as XML (`.mmp`) or compressed XML (`.mmpz`). Use the LMMS CLI `dump` to decompress and `upgrade`/file writing to compress.

### Capabilities
- Full read/write of tracks, patterns, notes, instruments, effects, mixer, automation, controllers, project settings, UI layout.
- Deterministic and testable.
- No GUI interaction required.

### Limitations
- Does not affect a running LMMS instance until the project is reopened.
- Requires exact XML schema fidelity.
- Some runtime-only state (playback position, live plugin windows) is not represented.

### Compression
- `.mmpz` uses Qt `qCompress`/`qUncompress` (zlib with 4-byte length header).
- Python can replicate using `zlib` with the appropriate header, or simply call `lmms dump` / write `.mmp`.

## 2. Method B — LMMS CLI Integration

### Description
Invoke `lmms.exe` for rendering, conversion, and dumping.

### Capabilities
- Render entire project to WAV/FLAC/OGG/MP3.
- Render each track to separate files.
- Dump compressed projects to XML.
- Upgrade older projects.
- Import MIDI/Hydrogen.

### Limitations
- No runtime control of a running instance.
- Progress output is textual.
- No command for live playback control.

## 3. Method C — Windows GUI Automation (Best-Effort)

### Description
Drive the LMMS window using Win32 messages, keyboard shortcuts, and image/coordinate interaction.

### Capabilities
- Open menus via keyboard accelerators (Alt+F, etc.).
- Trigger shortcuts (Ctrl+1..7, F11, etc.).
- Capture screenshots for verification.

### Limitations
- Qt widgets are not exposed via UI Automation.
- Fragile across DPI, themes, and window layouts.
- Requires the window to be visible and focused.
- Cannot reliably enumerate or target individual controls.

## 4. Method D — Plugin-Specific Adapters

### Description
Adapt individual plugin windows or file-based preset formats.

### Capabilities
- Read/write instrument/effect parameters in project XML.
- Preset files under `presets/` and `data/presets/`.

### Limitations
- Plugin GUIs are not automatable via accessibility.
- Third-party VST/LV2 GUIs are external processes/windows.

## 5. Method E — Custom Native LMMS Bridge

### Description
Modify LMMS source to add an IPC or scripting interface, then rebuild.

### Capabilities
- Potentially full runtime access.

### Limitations
- Requires C++/Qt toolchain not currently installed.
- Requires maintaining a fork.
- Out of scope for Phase 1.

## 6. Method F — Local IPC

### Description
Use sockets/shared memory.

### Capabilities
- None on current Windows build (RemotePlugin uses POSIX sockets).

### Limitations
- Not available.

## 7. Method G — MIDI Integration

### Description
Use MIDI input/output and MIDI files.

### Capabilities
- Import/export MIDI.
- Live MIDI control of instrument tracks via configured MIDI ports.

### Limitations
- Requires external MIDI routing.
- Does not provide project structure control.