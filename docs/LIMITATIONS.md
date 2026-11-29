# Known limitations and unsupported operations

This document records what the LMMS MCP **cannot** do, why, and the supported
workaround. It is intentionally explicit: silent failure is worse than a clear
"unsupported" answer.

## 1. Real-time control / native bridge

**Status:** unsupported on this machine.

`lmms_bridge_status` reports:

```json
{"enabled_in_config": false, "available": false,
 "reason": "Native bridge component is not built/installed in this environment."}
```

Consequences:

- `lmms_get_transport_state` always returns `"state": "unknown"`. There is no
  reliable play/pause/position readback.
- Parameters cannot be turned while LMMS is playing.
- Live automation recording from GUI movements is not possible.
- A project already open in LMMS cannot be edited in place; write tools refuse
  files locked by another process.

Why: the current Windows session runs **without administrator privileges**
(`IsInRole(Administrator) = False`). That prevents installing a system-wide
C++/Qt toolchain (Visual Studio Build Tools, Qt SDK, CMake into `Program Files`),
registering build tools in `PATH`, and installing drivers or system services.
Consequently there is no `cl`, `g++`, `qmake`, `cmake` or Qt development headers
available here. LMMS 1.2.2 is a Qt 5.4.2 application; a native companion
(plugin or patched build) plus a Windows named pipe would be needed.

How to lift this limitation:

1. From an **administrator** session (or with an admin-approved per-user
   installer), install a C++17 compiler, CMake and Qt 5.4+ development files.
2. Build the native bridge against LMMS 1.2.2 sources from `native/`.
3. Enable it in `config/default.json` (`native_bridge.enabled = true`) and verify
   with `lmms_bridge_connect` / `lmms_bridge_status`.

A portable, per-user compiler could theoretically be unpacked into the user
profile, but Qt 5.4 development files matching LMMS 1.2.2 are not present and
cannot be installed system-wide without elevation.

Workaround today: edit project files offline with the project tools, then open
or re-open the project in LMMS. Use `lmms_transport` only as a best-effort
Space toggle.

## 2. Widget-level GUI automation

**Status:** unsupported; tools exist but report `supported: false`.

- `lmms_ui_list_controls`
- `lmms_ui_read_control`
- `lmms_ui_set_value`
- `lmms_ui_read_dialog` only re-lists windows; it does not read dialog contents.

Verified: UI Automation returns **0 descendants** for the LMMS main window
(`Qt5QWindowIcon`, Qt 5.4.2). There is no accessible tree to click a fader,
knob or curve. Window targeting, shortcuts (`Ctrl+O`, `Ctrl+S`, Space), menu
opening via Alt+key and clipboard-based path entry do work, but are
best-effort and depend on the interface language (tested in French).

Workaround: use project-file tools for precise changes; use GUI tools only to
open/save a project or toggle playback.

## 3. Opaque or external plugins

**Status:** partial.

17 instruments and 21 effects expose real parameter names discovered from LMMS
sources. VST, LV2, Carla, SF2/GIG and similar plugins store binary or
opaque state: their internal parameters cannot be enumerated or safely
rebuilt.

Workaround:

- Use `lmms_get_presets` / `lmms_load_preset` for these plugins.
- `set_plugin_raw_xml` inside `lmms_apply_project_changes` writes verbatim XML
  when you already know the plugin's internal structure. It is an escape
  hatch, not a parameter discovery mechanism.

## 4. Listening and live audio capture

**Status:** impossible from the MCP.

The server can render and validate files, but cannot hear them or capture
LMMS's live output. It cannot decide subjectively whether a mix "sounds good".

Workaround: use `lmms_analyze_audio` for objective evidence:

- peak / RMS (linear and dBFS), DC offset,
- silence ratio at −60 dBFS, clipping ratio at ±1.0,
- rough BPM from energy onsets (tempo octave may be ambiguous).

`lmms_validate_audio` only checks container integrity and basic WAV headers;
non-WAV output is reported as `"valid": "unverified"`.

## 5. Audio/MIDI device enumeration

**Status:** partial.

`lmms_list_audio_devices`, `lmms_get_audio_settings`, `lmms_list_midi_devices`
and `lmms_get_midi_settings` read configured values from `~/.lmmsrc.xml`.
They do **not** enumerate the devices currently present on the system.

Settings writes while LMMS is running now return a warning: LMMS may overwrite
`.lmmsrc.xml` when it exits. Restart LMMS after changing these values.

## 6. Live document state

**Status:** unsupported.

The MCP does not read an in-memory, unsaved project from the running LMMS
instance. It cannot see unsaved GUI edits and cannot make them without closing
or re-opening the project. Tools deliberately refuse to write a file detected
as in use.

Workaround: work on a copy (`lmms_copy_project`), render/verify, then open the
result in LMMS.

## 7. Automation targets

**Status:** partial.

Automation patterns, points and controller connections are supported through
LMMS model paths such as
`/lmms-project/song/trackcontainer/track[1]/instrumenttrack@vol`. There is no
mapping from GUI object IDs or widget coordinates to controllers, so automation
cannot be attached by clicking a control.

## 8. Timing and theory edge cases

- Non-4/4 time signatures are only partially handled; some duration helpers
  assume 4/4.
- Interval semantics in note transforms are basic and not a full music-theory
  engine.
- Track selectors by name are ambiguous when several tracks share the same
  name; prefer track indices in scripts.

## 9. Environment restrictions

- Paths are restricted to `authorized_project_directories` and
  `default_export_directory` in `config/default.json`.
- GUI automation and rendering are gated by explicit config flags.
- No compiler/Qt SDK is available here, so the native bridge cannot be built.

## 10. Non-administrator session

The Windows account used for this MCP session is **not an administrator**.
This is the root cause of several restrictions above:

- **No toolchain installation:** MSVC Build Tools, Qt SDK and CMake cannot be
  installed into protected locations such as `C:\Program Files`, nor registered
  machine-wide. That blocks the native bridge and any compiled helper.
- **No system drivers or services:** virtual MIDI cables (loopMIDI), virtual
  audio capture devices (VB-CABLE) and low-level WASAPI loopback tools usually
  require elevation. Without them the MCP cannot capture LMMS's live output or
  inject MIDI into LMMS.
- **System-wide audio/MIDI device changes** may be refused or overwritten;
  this is why device tools only read `.lmmsrc.xml` and warn when LMMS is running.
- **Focus/foreground automation is constrained** by Windows foreground-lock
  rules between unelevated processes; it works here but remains best-effort.

This does **not** explain everything: the empty UI Automation tree is a property
of LMMS 1.2.2 / Qt 5.4.2 itself, and opaque VST internals are a format issue.
Elevation alone would not fix those two points.

## How to help remove these limitations

1. Run an elevated (administrator) session and provide a Windows C++17 + Qt 5.4
   toolchain, then help implement the native bridge described in
   `native/README.md`.
2. Contribute a Qt accessibility adapter or widget-locator database.
3. Add source-derived parameter metadata for VST/LV2/Carla plugins.
4. Improve header-only validation for FLAC/OGG/MP3 renders.
