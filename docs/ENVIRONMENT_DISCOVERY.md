# LMMS Environment Discovery Report

## 1. Scope

This document records the actual environment and LMMS installation discovered on the user's machine. No global packages were installed, no administrator privileges were requested, no Windows configuration was changed, and the existing LMMS installation was not modified. Disposable test files were created only under `C:\Users\Ch0c0leg0\Documents\lmms-mcp-test`.

## 2. Host Environment

| Item | Value |
|---|---|
| Hostname | LAPTOP-7O0TULEC |
| OS | Microsoft Windows 11 Famille (Windows 10 Home branding), 26H2 |
| OS version / build | 10.0.26300 (build 26300) |
| Architecture | x64-based PC, Intel64 Family 6 Model 186 |
| RAM | 15,980 MB total |
| Free disk (C:) | ~219.5 GiB (235,710,873,600 bytes) |
| Locale | fr-FR |
| Timezone | UTC+01:00 (Paris) |
| Administrator rights | Not available / not requested |

## 3. OpenCode Environment

| Item | Value |
|---|---|
| Execution environment | Native Windows (not WSL) |
| Session ID | `ses_de64d0d12ffe9ysGbgdcoF5Adm` |
| OpenCode CLI on PATH | Not found as a normal command |
| OpenCode runtime | `.cache/opencode/opencode-service-*.exe` (desktop/service runtime) |
| Browse extension | `browse` 0.0.17 configured; relay starts on demand |

## 4. Python Environment

| Item | Value |
|---|---|
| Python version | 3.14.7 |
| Executable | `C:\Users\Ch0c0leg0\AppData\Local\Python\pythoncore-3.14-64\python.exe` |
| pip | 26.2.1 |
| Useful installed packages | `pywin32 312`, `psutil 7.2.2`, `lxml 6.1.3`, `defusedxml 0.7.1`, `Pillow 12.3.0` |
| Not installed | `pywinauto`, `comtypes`, `uiautomation`, `pyautogui` |

## 5. Development Toolchain

| Tool | Status |
|---|---|
| git | Available (`C:\Users\Ch0c0leg0\AppData\Local\Programs\Git\cmd\git.exe`) |
| cmake | Not found |
| gcc / g++ | Not found |
| mingw32-make / make | Not found |
| msbuild / Visual Studio | Not found |
| qmake / Qt development headers | Not found |
| pip | Available |

Conclusion: there is no C/C++/Qt build toolchain installed at user level. Building a customized LMMS executable or a native C++ control bridge is not currently possible without installing tooling, which is out of scope for this phase and would require explicit user approval.

## 6. LMMS Installation

| Item | Value |
|---|---|
| Installation type | Portable |
| Root | `C:\Users\Ch0c0leg0\Documents\LMMSPortable` |
| Executable | `C:\Users\Ch0c0leg0\Documents\LMMSPortable\App\LMMS\lmms.exe` |
| Version | 1.2.2 |
| Build string | `LMMS 1.2.2 (win32 i386, Qt 5.4.2, GCC 4.9.4 20150716 (prerelease))` |
| Architecture | 32-bit (i386) |
| Qt version | 5.4.2 |
| Compiler | GCC 4.9.4 |
| User configuration | `C:\Users\Ch0c0leg0\.lmmsrc.xml` |
| User working directory | `C:\Users\Ch0c0leg0\Documents\lmms` |

### 6.1 LMMS User Configuration

From `.lmmsrc.xml`:

- Language: `fr`
- Audio device: `SDL (Simple DirectMedia Layer)`
- MIDI device: `WinMM MIDI`
- Frames per audio buffer: `256`
- HQ audio: disabled
- VST directory: `C:\Program Files (x86)\VstPlugins\`
- LADSPA directory: `C:\Users\Ch0c0leg0\Documents\lmms\plugins\ladspa\`
- GIG directory: `C:\Users\Ch0c0leg0\Documents\lmms\samples\gig\`
- SoundFont directory: `C:\Users\Ch0c0leg0\Documents\lmms\samples\soundfonts\`
- Working directory: `C:\Users\Ch0c0leg0\Documents\lmms\`
- Auto-save: enabled (interval 2 minutes)
- VST embedding method: `win32`
- Sync VST plugins: enabled

### 6.2 LMMS Process State

- LMMS was not running at the start of discovery.
- During GUI inspection, multiple independent `lmms.exe` instances were launched manually and later terminated. This confirmed that LMMS does not enforce a single instance on this build.
- No persistent LMMS background service exists.

### 6.3 Installed Data and Plugins

- Native plugin DLLs: 40+ (see `docs/LMMS_FEATURE_INVENTORY.md`).
- LADSPA plugin DLLs: 100+.
- Optional plugin: `libcarla_native-plugin.dll`.
- Bundled data: presets, samples, wavetables, STK raw waves, themes, backgrounds, locale files, demo/tutorial/shortie/template projects.
- User content under `Documents\lmms`: `projects`, `samples`, `presets`, `templates`, `plugins`.

### 6.4 Accessibility / UI Automation Limitation

- Qt accessibility plugins are not present in the installation.
- Setting `QT_ACCESSIBILITY=1` did not expose child controls through Windows UI Automation.
- `EnumChildWindows` returned zero child windows for the main window.
- Therefore, LMMS controls cannot be discovered or driven through standard Windows UI Automation. Alternative control methods (project-file editing, CLI, image/coordinate automation) are required.

## 7. LMMS CLI Audit

Verified against the installed binary (`lmms.exe --help`).

### 7.1 Available Actions

| Action | Syntax | Status |
|---|---|---|
| GUI mode | `lmms [options] [project]` | Available |
| Dump | `lmms dump <in>` | Available; outputs uncompressed XML to stdout |
| Render | `lmms render <project> [options]` | Available; tested successfully |
| Render tracks | `lmms rendertracks <project> [options]` | Available; tested successfully |
| Upgrade | `lmms upgrade <in> [out]` | Available; tested successfully |
| Import | `--import <in> [-e]` (global option) | Advertised; not tested in this phase |
| Compress | `compress <in>` | Advertised in upstream source/help but **not present** in this binary |
| Make bundle | `makebundle <in> [out]` | Advertised in upstream source/help but **not present** in this binary |

### 7.2 Global Options

- `--allowroot`
- `-c, --config <configfile>`
- `-h, --help`
- `-v, --version`

### 7.3 GUI-Mode Options

- `--geometry <geometry>` (`<width>x<height>+<x>+<y>`)
- `--import <in> [-e]` (import MIDI or Hydrogen file; `-e` exits after import)

### 7.4 Render Options

- `-a, --float` (32-bit float bit depth)
- `-b, --bitrate <bitrate>` (KBit/s, default 160)
- `-f, --format <format>` (`wav`, `flac`, `ogg`, `mp3`)
- `-i, --interpolation <method>` (`linear`, `sincfastest` default, `sincmedium`, `sincbest`)
- `-l, --loop`
- `-m, --mode` (`s`, `j`, `m`; default `j`)
- `-o, --output <path>` (file for `render`, directory for `rendertracks`)
- `-p, --profile <out>`
- `-s, --samplerate <samplerate>` (44100 default, up to 192000)
- `-x, --oversampling <value>` (`1`, `2`, `4`, `8`; default `2`)

### 7.5 CLI Test Results

| Test | Result |
|---|---|
| `--version` | Success; printed `LMMS 1.2.2` |
| `--help` | Success |
| `dump test.mmpz` | Success; produced 167 lines of XML |
| `render test.mmpz -o render.wav -f wav` | Success; produced 1,209,438-byte WAV |
| `rendertracks test.mmpz -o tracks -f wav` | Success; produced 7 track WAV files |
| `upgrade test.mmpz out.mmp` | Success; produced uncompressed XML |
| `upgrade test.mmpz test_upgraded.mmpz` | Success; produced compressed project |

## 8. LMMS Source Code Investigation

- Source cloned (shallow) from `https://github.com/LMMS/lmms` into `C:\Users\Ch0c0leg0\Documents\lmms-source`.
- Major systems identified:
  - Application core: `src/core/Engine.cpp`, `AudioEngine.cpp`, `Song.cpp`, `Track.cpp`, `TrackContainer.cpp`, `Mixer.cpp`
  - Tracks: `InstrumentTrack`, `PatternTrack`, `SampleTrack`, `AutomationTrack`, `MidiClip`
  - Instruments: `Instrument.cpp`, `InstrumentFunctions.cpp`, plugin implementations under `plugins/`
  - Effects: `Effect.cpp`, `EffectChain.cpp`
  - Automation: `AutomatableModel.cpp`, `AutomationClip.cpp`, `AutomationNode.cpp`, `Controller.cpp`, `ControllerConnection.cpp`
  - GUI: `src/gui/MainWindow.cpp`, editors, views, widgets
  - Plugins: `Plugin.cpp`, `PluginFactory.cpp`, `RemotePlugin.cpp`
- No built-in IPC (sockets/shared memory) is available on the Windows build; `RemotePlugin` uses Unix domain sockets on POSIX systems.
- Therefore, a native runtime bridge would require modifying and recompiling LMMS, which is not possible with the current toolchain.

## 9. GUI Audit Summary

- Main menus: File, Edit, View, Tools (conditional), Help.
- View menu exposes Song Editor, Pattern Editor, Piano Roll, Automation Editor, Mixer, Controller Rack, Project Notes, Fullscreen, detach/attach all subwindows, smooth scroll, note labels.
- Tool plugins exposed in Tools menu: LADSPA Browser and Tap Tempo (LadspaEffect may also register).
- Editors identified from source: Song Editor, Pattern Editor, Piano Roll, Automation Editor, Mixer, Controller Rack, Project Notes, plus instrument/effect dialogs.
- Accessibility limitation recorded: standard UI Automation cannot enumerate LMMS controls.

## 10. Recommendations

1. Primary control method: native project-file editing (`.mmp`/`.mmpz`) using the documented XML schema.
2. Secondary: LMMS CLI for rendering and format conversion.
3. Tertiary: coordinate/image-based GUI automation for features not exposed in project files, with explicit limitation that it is fragile.
4. A custom native bridge is not feasible in the current environment without installing a C++/Qt toolchain and rebuilding LMMS.
5. GUI automation should be treated as best-effort and verified by screenshots/output files.