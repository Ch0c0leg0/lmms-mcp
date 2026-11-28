# GUI Automation

## Feasibility

LMMS uses Qt 5.4.2. Its controls are not exposed through Windows UI Automation. GUI automation is therefore best-effort and limited to window management, keyboard shortcuts, and visual verification.

## Implemented Tools

- lmms_ui_list_windows
- lmms_ui_inspect
- lmms_ui_list_controls (returns limitation)
- lmms_ui_read_control (unsupported)
- lmms_ui_activate_control
- lmms_ui_set_value (unsupported)
- lmms_ui_open_menu
- lmms_ui_execute_action
- lmms_ui_read_dialog
- lmms_open_project
- lmms_save_current_project
- lmms_transport
- lmms_get_gui_state

## Safety

- All keyboard actions verify an LMMS window is focused first.
- Destructive operations are not performed automatically.
- Control-level modification is explicitly reported as unsupported.