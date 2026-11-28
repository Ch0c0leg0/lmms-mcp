# Phase 15 — Remaining Limitations

## Unresolved Issues

1. **MIDI import validation**: Not tested. Requires generating test MIDI files and verifying import behavior in LMMS.

2. **Track parameter validation**: Ranges for volume/pan/pitch not discovered. Requires inspecting LMMS source or GUI.

3. **Timing for non-4/4 signatures**: `duration_ticks` has semantic issues for compound meters. Requires deeper investigation.

4. **Interval calculations**: `interval_name` uses modulo 13. Requires clarification of intended behavior.

5. **GUI placeholders**: `lmms_ui_list_controls`, `lmms_ui_read_control`, `lmms_ui_set_value` remain unsupported (Qt not exposed via UIA).

6. **Native bridge**: Not built (no C++/Qt toolchain available).

7. **GUI transport**: Best-effort only (Space key in focused editor).

8. **MIDI export**: Not available in this LMMS binary.

9. **Project bundling**: Not available in this LMMS binary.

10. **Device enumeration**: Not implemented.

11. **Automation target connections**: Object IDs not implemented.

12. **Track deletion ambiguity**: Duplicate names not handled safely.

13. **Audio settings safety**: Live application state not detected before modification.

14. **Project opening**: File dialog automation not possible without UIA.

## Technical Reasons

- **No C++/Qt toolchain**: Native bridge cannot be built.
- **Qt 5.4.2 accessibility**: Controls not exposed via Windows UI Automation.
- **LMMS 1.2.2 limitations**: No MIDI export CLI, no bundle CLI.
- **Complex XML structures**: Some features (automation targets, controller connections) require deeper understanding of LMMS internals.

## Recommendations for Future Work

1. Install a portable C++/Qt toolchain to build the native bridge.
2. Investigate Qt accessibility plugins for GUI automation.
3. Implement automation target connections via project XML.
4. Add parameter range discovery from LMMS source.
5. Implement device enumeration via Windows APIs.
6. Add MIDI import testing with generated test files.