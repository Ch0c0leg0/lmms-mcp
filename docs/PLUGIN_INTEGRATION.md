# Plugin, Instrument, Effect and Preset Integration

## Discovery

- Instruments discovered from installed plugin DLLs mapped to known native instrument set.
- Effects discovered similarly.
- Parameters discovered dynamically from LMMS source `saveSettings` calls when source is available.

## Parameter Control

- Generic get/set of instrument child attributes.
- Effect chain manipulation: add, remove, reorder (via position), parameter set.
- Track-level and mixer-level effects distinguished in listing.

## Presets

- `.xpf` preset files discovered under LMMS data and user preset directories.
- Load preset replaces a track's instrumenttrack element with preset's instrumenttrack.
- Save preset wraps a track's instrumenttrack into a multimediaproject preset file.

## Known Limitations

- VST/LV2/Carla plugin GUIs are not controllable.
- Parameter ranges are not statically known for all plugins; validation is basic.
- Preset compatibility depends on LMMS version.