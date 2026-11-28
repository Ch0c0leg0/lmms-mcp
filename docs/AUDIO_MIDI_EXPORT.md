# Audio, MIDI and Export

## Audio Settings

- Read/write basic settings in `.lmmsrc.xml`: buffer size, HQ audio, audio device, MIDI device.
- Device enumeration is not implemented.

## Playback

- Live transport is not available without native bridge.
- GUI transport is best-effort via Space in focused editor.

## MIDI

- MIDI import via LMMS CLI (`--import`).
- MIDI export not available in this LMMS build via CLI.

## Rendering

- Full project and per-track rendering via LMMS CLI.
- Output validation for WAV: channels, sample rate, frames, duration.

## Bundling

- `makebundle` not available in this LMMS binary.