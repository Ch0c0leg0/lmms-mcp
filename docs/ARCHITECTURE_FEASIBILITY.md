# Architecture Feasibility Report

## 1. Native Project-File Editing

**Viability: High**

- LMMS projects are XML (`.mmp`) or Qt-compressed XML (`.mmpz`).
- Schema is stable and fully observable via `lmms dump`.
- Read/write can be implemented in Python with `lxml` and `zlib`/Qt-compatible compression.
- This is the most reliable and complete control surface available without modifying LMMS.

**Limitations:** No live runtime updates; requires reopen.

## 2. LMMS CLI Integration

**Viability: High (limited scope)**

- Rendering, conversion, dumping, and import are supported and tested.
- Easy to invoke from Python via subprocess.

**Limitations:** No playback control, no live editing, no plugin GUI control.

## 3. Windows GUI Automation

**Viability: Low to Medium**

- Window-level operations and keyboard shortcuts work.
- Standard accessibility (UI Automation) does not expose Qt widgets.
- Image/coordinate automation is possible but fragile.

**Limitations:** High fragility; unsuitable as primary control method.

## 4. Plugin-Specific Adapters

**Viability: Medium**

- Plugin parameters are serialized in project XML.
- Presets are file-based.
- Plugin GUIs remain inaccessible.

**Limitations:** Runtime plugin UI cannot be driven.

## 5. Custom Native LMMS Control Bridge

**Viability: Not feasible in current environment**

- Would require modifying LMMS source and rebuilding.
- No C++/Qt toolchain is installed.
- User is not an administrator.

**Conclusion:** Not recommended now; revisit if toolchain is installed.

## 6. Local IPC

**Viability: Not available**

- No IPC mechanism in Windows build.
- `RemotePlugin` uses POSIX sockets.

## 7. MIDI Integration

**Viability: Medium (supplementary)**

- MIDI import/export works.
- Live MIDI control possible via external routing.

**Limitations:** Does not expose project structure or non-MIDI parameters.

## Overall Recommendation

Build the MCP server primarily on project-file editing plus CLI integration. Use GUI automation only for features that cannot be represented in project files, with explicit warnings. Do not attempt a native bridge in this phase.