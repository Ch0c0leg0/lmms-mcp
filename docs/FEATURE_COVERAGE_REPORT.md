# Feature Coverage Report

## Summary

- Total discovered features: 91
- DISCOVERED: 9
- IMPLEMENTED: 65
- VERIFIED: 15
- PARTIALLY_SUPPORTED: 0
- UNSUPPORTED: 1
- BLOCKED: 1

## Verified Features

Project rendering, dumping, upgrading, master settings, track and pattern operations, instrument and effect parameter edits, mixer channels, audio settings, and musical pitch/timing utilities have been exercised against the installed LMMS.

## Unsupported

- GUI accessibility via Windows UI Automation.

## Blocked

- Native LMMS control bridge (no compiler/toolchain available).

## Remaining Work

- Deep plugin-specific adapters for all instruments/effects.
- Automation target creation tools.
- Advanced arrangement/section semantics.
- Live transport without native bridge.
- MIDI export and project bundling (not available in this LMMS binary).