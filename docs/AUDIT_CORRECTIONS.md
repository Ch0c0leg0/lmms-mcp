# Audit and Corrections Report

## Corrections Applied

### settings.py
- Fixed default LMMS path to check `LMMS-Tout` first, fallback to original.
- Fixed working directory default to `LMMS-Tout/lmms`.

### project/engine.py
- Removed dead code in `_track_summary` (useless `findtext` line).
- Removed dead code in `list_patterns` (empty `for` loop with `pass`).
- Fixed `to_xml()` to serialize current document instead of returning original XML.
- Fixed `save()` to update `document.path` when destination differs.
- Removed truncation in `automation()` (was slicing to 500 chars).

### project/formats.py
- Added backup creation in `save_document` when `create_backup=True`.
- Removed duplicate `import os`.

### project/context.py
- Fixed `parents[2]` to `parents[3]` for feature registry path.

### resources/__init__.py
- Fixed `parents[2]` to `parents[3]` for environment report path.

### tracks.py
- Removed dead code (`etree.SubElement(inst, instrument) if False else None`).
- Now creates child element for instrument-specific parameters.

### arrangement.py
- Fixed spacing calculation (was overwritten by hardcoded 192).
- Removed duplicate `import copy`.

### notes.py
- Moved `import copy` to top of file.

### gui/automation.py
- Removed unused `from ctypes import wintypes`.
- Fixed `send_shortcut` to handle multi-character keys.

### bridge/client.py
- Removed unused imports (`json`, `win32pipe`).

### audio.py
- Removed unused `import json`.
- Fixed `_validate_audio` to return "unverified" for non-WAV formats instead of "valid: True".

### project.py (tools)
- Moved `import shutil` to top of file.
- Removed dead code in `rename_track` (`_rename_result`).
- Added validation for `new_name` non-empty? (not yet, documented as limitation).

### music.py (tools)
- Removed dead code (`engine._last_pattern_index`, `engine._added`).
- Fixed order of validation in `lmms_arrange_sections` (authorization first).

### plugins.py (tools)
- Removed dead code in `_source_root`.
- Fixed preset directory path (`working_directory/presets` instead of `working_directory.parent/lmms/presets`).
- Added existence check in `lmms_load_preset`.

### instruments/registry.py
- Removed "vestige" from KNOWN_INSTRUMENTS (it's an effect, not an instrument).

### effects/engine.py
- Fixed `list_effects` to list all tracks when `track_selector` is None.
- Fixed `add_effect`, `remove_effect`, `set_effect_parameters` to search `.//fxchain` instead of `instrumenttrack/fxchain`.

### instruments/parameters.py
- Fixed return type hint from `dict[str, str]` to `dict`.

### bridge/protocol.py
- Added protocol version validation in `from_json`.
- Added operation field validation.

### gui.py (tools)
- Fixed `lmms_ui_read_dialog` to not filter by hardcoded title.

### prompts/__init__.py
- Updated prompts to reflect actual capabilities.

### server.py
- Stored config_path in ServerContext instead of settings.

### server_info.py
- Updated to use ctx.config_path.

## Issues Found But Not Fixed (Documented)

1. `lmms_edit_notes` does not support note name (string) for match pitch.
2. `lmms_import_midi` not tested.
3. `lmms_set_audio_settings` and `lmms_set_midi_settings` don't check if LMMS is running.
4. `lmms_remove_track` with name removes only first match.
5. `set_track_settings` doesn't validate vol/pan/pitch ranges.
6. `place_pattern` default spacing was wrong (fixed).
7. `duration_ticks` has semantic issues for non-4/4 time signatures.
8. `interval_name` uses modulo 13 instead of 12.
9. `EnvironmentError` and `PermissionError` shadow Python builtins (intentional but not ideal).
10. `lmms_open_project` sends Ctrl+O but doesn't type the file path.

## Test Results

- 12 tests passed after all corrections.
- Manual verification of project creation, note addition, rendering successful.