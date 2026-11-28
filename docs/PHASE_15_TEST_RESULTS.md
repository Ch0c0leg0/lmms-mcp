# Phase 15 — Test Results

## Automated Tests

- Total: 12
- Passed: 12
- Failed: 0
- Skipped: 0

## Manual Tool Tests

| Tool | Result |
|---|---|
| lmms_get_status | PASS |
| lmms_get_capabilities | PASS |
| lmms_run_diagnostics | PASS |
| lmms_get_server_info | PASS |
| lmms_list_projects | PASS |
| lmms_inspect_project | PASS |
| lmms_get_project_overview | PASS |
| lmms_list_tracks | PASS |
| lmms_get_track_details | PASS |
| lmms_set_project_settings | PASS |
| lmms_rename_track | PASS |
| lmms_get_pattern_notes | PASS (with tracks that have patterns) |
| lmms_list_instruments | PASS |
| lmms_list_effects | PASS |
| lmms_get_presets | PASS |
| lmms_get_instrument_parameters | PASS |
| lmms_set_instrument_parameters | PASS (verified persistence) |
| lmms_add_effect | PASS |
| lmms_get_mixer_channels | PASS |
| lmms_get_automation | PASS |
| lmms_get_sample_references | PASS |
| lmms_get_controllers | PASS |
| lmms_render_audio | PASS (WAV validated) |
| lmms_list_audio_devices | PASS |
| lmms_get_audio_settings | PASS |
| lmms_ui_list_windows | PASS |
| lmms_get_gui_state | PASS |
| lmms_bridge_status | PASS |
| lmms_pitch_to_midi | PASS |
| lmms_midi_to_pitch | PASS |
| lmms_chord | PASS |
| lmms_scale | PASS |
| lmms_timing_convert | PASS |
| lmms_create_automation_pattern | PASS |
| lmms_get_automation_patterns | PASS |

## LMMS Integration Tests

- Project creation with notes: PASS (rendered successfully)
- Project modification (tempo, track rename): PASS (reloaded and verified)
- Instrument parameter change: PASS (persisted after reload)
- Effect addition: PASS (rendered successfully)
- Automation pattern creation: PASS (verified in LMMS dump)
- Audio rendering: PASS (WAV: 2 channels, 44100 Hz, valid)

## Known Untested Tools

- lmms_edit_notes (pitch filtering improved but not tested with note names)
- lmms_import_midi (not tested)
- lmms_set_audio_settings (not tested)
- lmms_set_midi_settings (not tested)
- lmms_remove_track (not tested with duplicate names)
- lmms_set_track_settings (not tested)
- lmms_arrange_pattern (not tested)
- lmms_arrange_sections (not tested)
- lmms_load_preset (not tested)
- lmms_save_preset (manually tested)
- lmms_remove_effect (not tested)
- lmms_set_effect_parameters (not tested)
- lmms_validate_project (not tested)
- lmms_ui_inspect (not tested)
- lmms_ui_activate_control (not tested)
- lmms_ui_open_menu (not tested)
- lmms_ui_execute_action (not tested)
- lmms_ui_read_dialog (not tested)
- lmms_open_project (not tested)
- lmms_save_current_project (not tested)
- lmms_transport (not tested)
- lmms_bridge_connect (not tested, bridge unavailable)
- lmms_bridge_disconnect (not tested)
- lmms_bridge_call (not tested, bridge unavailable)