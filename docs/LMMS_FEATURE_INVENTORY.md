# LMMS Feature Inventory (Actual Installation)

## 1. Application-Level Features

### Menus

#### File
- New
- New from template
- Open
- Recent projects
- Save
- Save As
- Save as New Version
- Save as default template
- Import (MIDI or Hydrogen)
- Export project
- Export tracks
- Export MIDI
- Quit

#### Edit
- Undo / Redo
- Scales and keymaps (microtuner)
- Settings (audio, MIDI, paths, UI, etc.)

#### View
- Song Editor
- Pattern Editor
- Piano Roll
- Automation Editor
- Mixer
- Controller Rack
- Project Notes
- Fullscreen
- Detach all subwindows
- Attach all subwindows
- Smooth scroll
- Enable note labels in piano roll

#### Tools (conditional)
- LADSPA Browser
- Tap Tempo

#### Help
- Online Help
- About

### Toolbar
- New project
- New project from template
- Open
- Save
- Undo / Redo
- (Other tool buttons may vary by version)

### Windows / Editors
- Song Editor
- Beat+Bassline Editor (Pattern Editor)
- Piano Roll
- Automation Editor
- Mixer
- FX Mixer (embedded in Mixer view)
- Controller Rack
- Project Notes
- Microtuner / scales and keymaps
- Settings dialog
- LADSPA browser
- Instrument and effect plugin windows
- Sample/file browsers (sidebars)

### Panels / Dockable Elements
- Song Editor track container
- Beat+Bassline track container
- Mixer channel strips
- FX mixer channels
- Controller rack
- Sidebars: sample browser, preset browser, plugin browser, file browser

### Preferences / Settings
- Audio backend and device selection
- MIDI device selection
- Buffer size / HQ audio
- Paths (working dir, VST, LADSPA, GIG, SoundFont, STK, backgrounds, artwork)
- UI options (waveform display, auto-save, VST embedding, tooltips, etc.)
- Language

## 2. Project and Composition Features

### Project-Level
- BPM / tempo
- Time signature numerator/denominator
- Master volume
- Master pitch
- Project notes (rich text)
- Timeline loop markers (`lp0pos`, `lp1pos`, `lpstate`)
- Track layout positions and visibility

### Track Types
- Instrument track
- Sample track
- Beat/Bassline track (pattern track container)
- Automation track
- Pattern track
- Hidden automation track
- Event track (defined in source)
- Video track (defined in source)

### Clip / Pattern Types
- Note patterns
- Automation patterns
- Sample clips
- MIDI clips

### Note Features
- Key (MIDI note number)
- Position (ticks)
- Length (ticks, negative for drum hits)
- Volume
- Pan

### Pattern Features
- Steps count
- Position
- Mute
- Name
- Type (0 = drum pattern, 1 = melody pattern)

## 3. Instrument Features

### Native Instruments
- AudioFileProcessor
- BitInvader
- FreeBoy
- GigPlayer
- Kicker
- Lb302
- Monstro
- Nes
- OpulenZ
- Organic
- Patman
- Sf2Player
- Sfxr
- Sid
- SlicerT
- Stk
- TripleOscillator
- Vibed
- Watsyn
- Xpressive
- ZynAddSubFx

### Instrument Track Parameters (common)
- Base note
- Pitch range
- Use master pitch
- Volume
- Pitch
- FX channel
- Pan
- Instrument-specific parameters
- Note range / chord creator
- Arpeggiator
- MIDI port (input/output channel, velocity, etc.)
- Envelope and filter (eldata: volume/cut/resonance envelopes)
- FX chain

## 4. Effects

### Native Effects
- Amplifier
- BassBooster
- Bitcrush
- Compressor
- CrossoverEQ
- Delay
- Dispersion
- DualFilter
- DynamicsProcessor
- Eq
- Flanger
- FrequencyShifter
- GranularPitchShifter
- LOMM
- MultitapEcho
- Oscilloscope
- PeakControllerEffect
- ReverbSC
- SlewDistortion
- SpectrumAnalyzer
- StereoEnhancer
- StereoMatrix
- Vectorscope
- Vestige
- WaveShaper
- (and more)

### Effect Architecture
- Effect chain per track/channel
- Enable/disable
- Number of effects
- Effect parameters (per effect)

### Plugin Formats
- Native LMMS plugins (`.dll` on Windows)
- LADSPA (`.dll` in LADSPA directory)
- VST (via `vsteffect.dll` / `vestige.dll`; directory configurable)
- LV2 (source support; installed plugins may vary)
- Carla (native plugin bridge)
- SoundFonts (SF2) via Sf2Player
- GIG samples via GigPlayer
- STK instruments

## 5. Mixer

- Master channel
- Multiple FX channels
- Channel volume, mute, solo
- FX chain per channel
- Send/return routing

## 6. Automation

- Automation tracks
- Automation patterns
- Targets: tempo, time signature numerator/denominator, master volume, master pitch, instrument/effect parameters
- Controllers: LFO, peak controller, MIDI CC
- Linked model groups

## 7. MIDI / Controllers

- MIDI import/export
- MIDI port configuration per instrument track
- Controller rack
- MIDI CC rack
- Microtuner / scales and keymaps

## 8. Sample / File Handling

- Sample browser
- Preset browser
- Plugin browser
- File browser
- Sample tracks
- Audio file processor instrument
- Supported sample formats (via libsndfile): WAV, FLAC, OGG, MP3, etc.

## 9. CLI Features

- GUI launch
- Project dump (decompression)
- Rendering (full project)
- Per-track rendering
- Project upgrade
- MIDI/Hydrogen import
- (Compress and bundle not available in this binary)

## 10. Project File Features

- `.mmp` (uncompressed XML)
- `.mmpz` (qCompress-compressed XML)
- XML serialization of all tracks, patterns, notes, instruments, effects, mixer, automation, controllers, UI layout, project notes, timeline

## 11. Accessibility Limitation

- LMMS controls are not exposed via Windows UI Automation.
- GUI automation must rely on window-level operations, keyboard shortcuts, or image/coordinate interaction.