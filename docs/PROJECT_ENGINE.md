# LMMS Project Engine

## Overview

The project engine provides bidirectional read/write access to LMMS `.mmp` and `.mmpz` files.

## Formats

- `.mmp`: uncompressed XML.
- `.mmpz`: Qt `qCompress` format (4-byte big-endian size + zlib).

## Preservation Strategy

The engine parses the original XML with lxml and modifies the in-memory tree in place. Unknown elements, attributes, ordering, and plugin states are preserved. Serialization writes the same tree with minimal changes.

## Transaction Workflow

1. Verify source exists.
2. Compute SHA-256 hash.
3. Create backup.
4. Load working copy.
5. Apply changes.
6. Validate XML.
7. Detect concurrent modification.
8. Serialize to temporary file.
9. Atomically replace destination.
10. Return result.

Dry-run mode serializes to a temporary file without committing.

## Safety

- Authorized project directories enforced.
- File-in-use detection via psutil when available.
- Concurrent modification detection via hash comparison.
- Backups stored in configured backup directory.
- Undo restores the last backup.

## MCP Tools

- `lmms_list_projects`
- `lmms_inspect_project`
- `lmms_get_project_overview`
- `lmms_list_tracks`
- `lmms_get_track_details`
- `lmms_copy_project`
- `lmms_set_project_settings`
- `lmms_rename_track`
- `lmms_apply_project_changes`
- `lmms_undo_last_change`

## Supported Modifications

- Project settings: BPM, time signature, master volume, master pitch.
- Track rename.
- Generic change list with `set_project_settings` and `rename_track`.

## Known Limitations

- Only verified fields are modified.
- Plugin-specific deep editing is not yet implemented.
- Live LMMS in-memory state cannot be determined with certainty.