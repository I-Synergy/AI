# Item links next to a project's own skills and agents

**Status:** DONE

## Steps
- [x] `sync-platforms.py`: link `.ai/` skills and agents per item when the client folder holds the project's own files
- [x] Tests in `.ai/tests/test_sync_platforms.py`
- [x] README, TEMPLATE-USAGE, TEMPLATE-FAQ and the `sync-platforms` skill
- [x] Update README.md for the change

## Notes
- Same rules and record file (`.ai/tmp/platform-links.json`) as I-Synergy/AIWorkspaceManager#27.
- The script does not edit `.gitignore`; the extension does.
- Not run on Windows.
