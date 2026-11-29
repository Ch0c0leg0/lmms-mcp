# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.2.7] - 2026-11-29

### Changed

- Removed 15 obsolete phase/audit reports and the stale machine-specific environment JSON from the repository. Current documentation is `README.md`, `CHANGELOG.md`, `docs/LIMITATIONS.md` and the kept design docs.
- `lmms://environment` is now generated live from the current configuration and OS instead of reading a stale, host-specific JSON file. No session IDs or old machine paths are published.

## [1.2.6] - 2026-11-29

### Fixed

- `set_track_settings` now writes volume/pan to `<sampletrack>` as well as `<instrumenttrack>`; sample-track level changes previously had no effect.
- Empty/whitespace-only track names are rejected instead of producing unnamed tracks.
- Mute/solo flags accept both booleans and string values from transactional changes.
- Audio/MIDI settings writes now warn when LMMS is running and may overwrite `.lmmsrc.xml` on exit.
- Added a regression test (36 tests total).

## [1.2.5] - 2026-11-29

### Added

- `lmms_analyze_audio`: objective analysis of PCM and IEEE-float WAV files (peak/RMS, dBFS, DC offset, silence and clipping ratios, rough BPM estimate) using only the standard library. Works with float renders produced by `lmms_render_audio(float_depth=true)`.
- `set_plugin_raw_xml` transactional change: writes verbatim XML into an instrument or effect, providing an escape hatch for opaque plugins (VST/LV2 blobs, ZynAddSubFX, SF2, etc.).
- Three new regression tests (35 total).

### Fixed

- `lmms_render_audio` now fails when the LMMS CLI exits non-zero or the output does not validate, instead of returning a stale file as a successful render.
- `lmms_validate_audio` now enforces the same authorized-directory policy as rendering and analysis.
- The RIFF fallback only reads the 12-byte header rather than the whole rendered file.
- `lmms_bridge_status` now probes the named pipe and reports a real connection instead of always claiming the bridge is unavailable.
- Refreshed stale tool-count documentation and server instructions.

## [1.2.4] - 2026-11-29

### Fixed

- `find_lmms_window` no longer selects LMMS tooltip/transient windows (generic title `lmms`) as the main window. Ctrl+O and other GUI shortcuts now target the real `Qt5QWindowIcon` LMMS window.
- Added a regression test (32 tests total).

## [1.2.3] - 2026-11-29

### Added

- `lmms_set_track_instrument` swaps an existing track's instrument plugin while preserving its notes and clips; also available as a `set_track_instrument` transactional change.
- Used to rebuild the heavy techno track with two LB302 bass/lead synths and deep cutoff/resonance/drive settings.

## [1.2.2] - 2026-11-29

### Added

- `lmms_apply_project_changes` now supports `set_track_settings`, `set_instrument_parameters`, `set_effect_parameters`, `set_pattern_properties` and `add_notes` in addition to project settings and track renames. Failed batches roll back atomically.
- Portable source discovery: `lmms_source_root` config key and `LMMS_SOURCE_ROOT` environment variable, with automatic probing next to `lmms.exe`. Removed hard-coded user paths from plugin discovery.
- Two regression tests for configuration and portable source discovery (31 tests total).

## [1.2.1] - 2026-11-29

### Fixed

- `lmms_open_project` now pastes the path with Ctrl+V instead of typing it (and sends Ctrl+V after filling the clipboard). Verified: the LMMS title changes to the requested project and no dialog remains open.
- Added regression coverage for clipboard-based path entry (29 tests total).

## [1.2.0] - 2026-11-29

### Added

- Deep instrument parameters: `lmms_get_instrument_parameters` now reports nested sections (envelopes, filter data, arpeggiator, MIDI port) and `lmms_set_instrument_parameters` accepts dotted paths such as `eldata.elvol.att` and friendly aliases (`cutoff`, `resonance`, `drive`).
- Deep effect parameters: aliases and dotted paths for `lmms_add_effect` / `lmms_set_effect_parameters`; listings now include the nested XML view.
- Shared parameter discovery helper that reads `saveSettings()` calls (including indexed names like `"vol" + is`) from the LMMS sources. All 17 instruments and 21 effects now expose real parameter names instead of almost none.
- Regression tests for plugin discovery, deep instrument parameters and effect aliases (28 tests total).

### Fixed

- `lmms_open_project` now presses Ctrl+L to focus Qt's location field, clearing stale dialogs reliably (included from the GUI fix branch).

### Verified

- Parameter edits on LB302 and Monstro persist in `.mmpz` files and change the rendered WAV output.

## [1.1.1] - 2026-11-28

### Fixed

- GUI window focus now attaches the calling thread to the foreground thread, retries the foreground change, and verifies it asynchronously. `lmms_ui_activate_control` reports `focused: true` reliably.
- `lmms_open_project` now focuses the file dialog itself, clears a stale dialog from a previous attempt, waits for the dialog to close, and reports the resulting LMMS window title.
- `send_shortcut` no longer leaves modifier keys pressed when the key is a special key such as Enter or Escape.
- Added regression tests for both GUI fixes (24 tests total).

## [1.1.0] - 2026-11-28

### Added

- Built-in Standard MIDI File reader for `lmms_import_midi`, replacing the LMMS CLI import path that could hang on a modal soundfont dialog.
- Built-in Hydrogen XML importer (`lmms_import_hydrogen`) with pattern, note and tempo conversion.
- Portable project bundling via `lmms_bundle_project`, including LMMS library samples.
- Full controller rack support: `lmms_add_controller`, `lmms_list_controllers`, `lmms_list_controllable_ids`, `lmms_connect_controller`, `lmms_disconnect_controller`.
- FX mixer channels and track routing tools.
- Sample track and sample clip tools, with bare-name resolution against the LMMS sample library.
- Expanded note, pattern, arrangement, automation, effects and plugin tools. 128 tools are now registered.
- 22 automated regression tests covering the new and corrected behaviours.

### Changed

- MCP tool errors are now structured JSON (`code`, `message`, `details`) with `isError=true`; internal exceptions are no longer masked.
- Controller connections now use real LMMS XML semantics (controller rack index, sibling `<connection>`, locator targets).
- README documents installation, OpenCode registration, authorized directories, implementation notes and known limitations.
- Feature registry updated to version `1.1.0`, phase `implementation`.

### Fixed

- Sample clip `src` values such as `kick04.ogg` now resolve to `data:/samples/drums/kick04.ogg`.
- Sample clip alias fields (`volume`, `offset`, `length`, `position`, `loop`) are normalized to LMMS attributes.
- Bundle output validation rejects non-project extensions.
- Hydrogen BPM is read from nested `<songProperties><bpm>` instead of defaulting to 120.
- Project format handling for `.mmpz` Qt qCompress payloads and backup/transaction edge cases.

### Known limitations

- The native C++/Qt control bridge is not implemented; `lmms_bridge_status` reports `available: false`.
- LMMS 1.2.2 Qt 5.4.2 controls are not exposed through UI Automation, so control-level GUI tools remain stubs. GUI window/shortcut automation is best-effort.
- External instruments/effects beyond discovered plugin metadata remain marked `DISCOVERED` in the feature registry.

## [1.0.0] - 2026-11-28

### Added

- Initial MCP server with project, track, instrument, effect, pattern, note, arrangement, rendering and diagnostics tools.
- AI-generated project disclaimer, contributing guide and contributor list.
- Windows setup, install, test and diagnostics scripts.
