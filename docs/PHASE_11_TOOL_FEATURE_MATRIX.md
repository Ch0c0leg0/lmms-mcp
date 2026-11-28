# Phase 11 — Tool to Feature Matrix

Representative mappings (one tool may cover multiple features):

| MCP Tool | Feature IDs | Control Mechanism | Project File | Live LMMS | Survives Reload | LMMS Accepts |
|---|---|---|---|---|---|---|
| lmms_set_project_settings | project.master_settings | Project XML | Yes | No | Yes | Yes (render tested) |
| lmms_rename_track | track.instrument | Project XML | Yes | No | Yes | Yes |
| lmms_add_notes | pattern.note | Project XML | Yes | No | Yes | Yes |
| lmms_set_instrument_parameters | instrument.* | Project XML | Yes | No | Yes | Yes |
| lmms_add_effect | effect.*, mixer.fx_chain | Project XML | Yes | No | Yes | Yes |
| lmms_render_audio | project.render | LMMS CLI | No | No | N/A | Yes |
| lmms_transport | (runtime transport) | GUI best-effort | No | Maybe | N/A | Not verified |
| lmms_bridge_* | native.bridge | IPC (unavailable) | No | No | N/A | No |
| lmms_ui_* | gui.* | Win32/keyboard | No | Maybe | N/A | Not verified |

## Notes

- Most project/music/plugin tools affect disk files only, not the live LMMS process.
- GUI tools may affect the live process but are not verified.
- Native bridge tools are blocked.