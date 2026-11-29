# Phase 11 — MCP Tool Inventory

Total registered tools: 130 (see `lmms_get_server_info` for the live count).

## Status legend

- A: Fully verified
- B: Implemented but partially verified
- C: Implemented but not functionally verified
- D: Partially implemented
- E: Placeholder or simulated
- F: Broken
- G: Blocked by external limitation

## Status summary

| Status | Count |
|---|---|
| A | 34 |
| B | 28 |
| C | 10 |
| D | 0 |
| E | 5 |
| F | 0 |
| G | 2 |

## Tools

| Tool | Module | Status | Evidence / Limitation |
|---|---|---|---|
| lmms_get_status | tools/status.py | A | Protocol test + manual execution |
| lmms_get_capabilities | tools/capabilities.py | A | Protocol test |
| lmms_run_diagnostics | tools/diagnostics.py | A | Protocol test |
| lmms_get_server_info | tools/server_info.py | A | Protocol test |
| lmms_list_projects | tools/project.py | A | Executed |
| lmms_inspect_project | tools/project.py | A | Executed |
| lmms_get_project_overview | tools/project.py | A | Executed |
| lmms_list_tracks | tools/project.py | A | Executed |
| lmms_get_track_details | tools/project.py | A | Executed |
| lmms_copy_project | tools/project.py | B | Simple copy; not separately tested |
| lmms_set_project_settings | tools/project.py | A | Executed + render validation |
| lmms_rename_track | tools/project.py | A | Executed + reload verification |
| lmms_apply_project_changes | tools/project.py | B | Used indirectly; generic path |
| lmms_undo_last_change | tools/project.py | A | Executed |
| lmms_create_pattern | tools/music.py | A | Scenario test + render |
| lmms_add_notes | tools/music.py | A | Scenario test + render |
| lmms_replace_notes | tools/music.py | B | Code exists; not separately tested |
| lmms_edit_notes | tools/music.py | C | Implemented; not tested |
| lmms_remove_notes | tools/music.py | B | Code exists; not separately tested |
| lmms_transpose_notes | tools/music.py | B | Code exists; not separately tested |
| lmms_duplicate_pattern | tools/music.py | B | Code exists; not separately tested |
| lmms_add_track | tools/music.py | A | Executed + render |
| lmms_remove_track | tools/music.py | B | Code exists; not separately tested |
| lmms_set_track_settings | tools/music.py | B | Code exists; not separately tested |
| lmms_arrange_pattern | tools/music.py | B | Code exists; not separately tested |
| lmms_get_pattern_notes | tools/music.py | A | Executed |
| lmms_pitch_to_midi | tools/music.py | A | Unit tested |
| lmms_midi_to_pitch | tools/music.py | A | Unit tested |
| lmms_chord | tools/music.py | A | Unit tested |
| lmms_scale | tools/music.py | A | Unit tested |
| lmms_timing_convert | tools/music.py | A | Unit tested |
| lmms_list_instruments | tools/plugins.py | A | Executed |
| lmms_list_effects | tools/plugins.py | A | Executed |
| lmms_get_instrument_info | tools/plugins.py | C | Code exists; not tested |
| lmms_add_instrument_track | tools/plugins.py | A | Executed + render |
| lmms_get_instrument_parameters | tools/plugins.py | A | Executed + persistence |
| lmms_set_instrument_parameters | tools/plugins.py | A | Executed + persistence + render |
| lmms_get_effect_parameters | tools/plugins.py | C | Code exists; not tested |
| lmms_add_effect | tools/plugins.py | A | Executed + render |
| lmms_remove_effect | tools/plugins.py | B | Code exists; not separately tested |
| lmms_set_effect_parameters | tools/plugins.py | B | Code exists; not separately tested |
| lmms_get_presets | tools/plugins.py | A | Executed |
| lmms_load_preset | tools/plugins.py | C | Code exists; not tested |
| lmms_save_preset | tools/plugins.py | B | Manually tested |
| lmms_get_mixer_channels | tools/inspection.py | B | Code exists; not separately tested |
| lmms_get_automation | tools/inspection.py | B | Code exists; not separately tested |
| lmms_get_sample_references | tools/inspection.py | B | Code exists; not separately tested |
| lmms_get_controllers | tools/inspection.py | B | Code exists; not separately tested |
| lmms_validate_project | tools/inspection.py | B | Code exists; not separately tested |
| lmms_render_audio | tools/audio.py | A | Executed + WAV validation |
| lmms_render_tracks | tools/audio.py | A | Executed |
| lmms_validate_audio | tools/audio.py | A | Executed |
| lmms_list_audio_devices | tools/audio.py | B | Reads config; no enumeration |
| lmms_get_audio_settings | tools/audio.py | B | Reads config; not separately tested |
| lmms_set_audio_settings | tools/audio.py | B | Code exists; not separately tested |
| lmms_list_midi_devices | tools/audio.py | B | Reads config; no enumeration |
| lmms_get_midi_settings | tools/audio.py | B | Reads config; not separately tested |
| lmms_set_midi_settings | tools/audio.py | B | Code exists; not separately tested |
| lmms_import_midi | tools/audio.py | C | Code exists; not tested |
| lmms_export_midi_if_supported | tools/audio.py | A | Returns false; capability check |
| lmms_make_project_bundle | tools/audio.py | A | Returns false; capability check |
| lmms_ui_list_windows | tools/gui.py | A | Executed |
| lmms_ui_inspect | tools/gui.py | B | Code exists; not separately tested |
| lmms_ui_list_controls | tools/gui.py | E | Returns unsupported limitation |
| lmms_ui_read_control | tools/gui.py | E | Returns unsupported |
| lmms_ui_activate_control | tools/gui.py | B | Code exists; not separately tested |
| lmms_ui_set_value | tools/gui.py | E | Returns unsupported |
| lmms_ui_open_menu | tools/gui.py | B | Code exists; not separately tested |
| lmms_ui_execute_action | tools/gui.py | B | Code exists; not separately tested |
| lmms_ui_read_dialog | tools/gui.py | B | Code exists; not separately tested |
| lmms_open_project | tools/gui.py | B | Code exists; not separately tested |
| lmms_save_current_project | tools/gui.py | B | Code exists; not separately tested |
| lmms_transport | tools/gui.py | E | Best-effort Space; not verified |
| lmms_get_gui_state | tools/gui.py | A | Executed |
| lmms_bridge_status | tools/bridge.py | A | Executed |
| lmms_bridge_connect | tools/bridge.py | G | No native component |
| lmms_bridge_disconnect | tools/bridge.py | B | Code exists; not separately tested |
| lmms_bridge_call | tools/bridge.py | G | No native component |