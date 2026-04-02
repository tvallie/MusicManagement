# Music Reorganizer GUI — Design

**Date:** 2026-04-02
**Status:** Approved

## Overview

A native macOS desktop app (PyQt6) wrapping the `reorganize-music.py` script with a wizard-style single-window UI. The app walks the user through folder selection → dry-run preview → live run, in sequence, within one window.

## Architecture

```
MusicManagement/
├── reorganize_music.py        # core logic (no sys.argv, no hardcoded paths)
├── main.py                    # app entry point
├── ui/
│   └── main_window.py         # MainWindow (QMainWindow)
├── config.json                # persisted default folder path (gitignored)
└── requirements.txt           # PyQt6
```

The original script's logic is extracted into `reorganize_music.py` with a clean function signature:

```python
def reorganize(base_dir: Path, dry_run: bool, callback: Callable[[str], None]) -> None
```

No `sys.argv`, no hardcoded paths. Both the CLI and GUI can call it directly.

## UI Layout

A single `QMainWindow` (~600px wide, resizable vertically) with three vertically-stacked sections that activate in sequence. No menu bar.

**Section 1 — Folder**
- Labeled path field showing the remembered default folder
- "Browse…" button opens a folder picker dialog
- Selection persisted to `config.json` on change

**Section 2 — Preview**
- "Preview" button triggers a dry-run in a `QThread`
- Log output streams line-by-line into a read-only `QTextEdit` pane
- On completion, summary line appears and "Run for real" button becomes enabled

**Section 3 — Run**
- "Run for real" button (disabled until preview completes)
- Live run appends to the same log pane (not cleared)
- Status bar shows spinner/text while running
- Success or error message shown on completion

## Data Flow

`WorkerThread(QThread)` wraps each call to `reorganize()`. Signals:

| Signal | Type | Purpose |
|---|---|---|
| `log_line` | `str` | One log message, appended to text pane |
| `finished` | `bool` | Run complete; `True` = success |
| `error` | `str` | Unexpected exception message |

The GUI passes a slot connected to the log pane as the `callback` argument.

## Error Handling

| Scenario | Behavior |
|---|---|
| Folder doesn't exist | Validated before preview; inline error shown |
| No processable folders | Shown in log pane, not a crash |
| Unexpected exception | Caught in thread, shown via `QMessageBox` |
| Button during active run | "Preview" and "Run" disabled while thread is running |

## Settings Persistence

`config.json` at the project root stores `{"base_dir": "/path/to/music"}`. Loaded on startup, written on folder change. Gitignored.
