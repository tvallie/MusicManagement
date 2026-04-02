# Design: Clear Comment Tags

**Date:** 2026-04-02
**Status:** Approved

## Goal

Add an optional "Clear comment tags" toggle to the Music Reorganizer that strips the comment metadata field from every audio file processed during a run.

## Approach

Integrated into the existing reorganize flow (Option A). Comment clearing happens during the copy step — files land in their new location already clean. A checkbox in the main window controls the feature; its state persists across sessions via `config.json`.

## Dependencies

Add `mutagen` to `requirements.txt`. Handles FLAC, MP3, M4A, AIFF, WAV.

## Core Logic (`reorganize_music.py`)

- `reorganize()` gains a `clear_comments: bool = False` parameter
- After each audio file is copied, if `clear_comments=True`, mutagen opens the destination copy and removes the comment field
- Comment field keys by format: FLAC → `COMMENT`, MP3 → `COMM` frames, M4A → `©cmt`
- Errors on a single file are caught, logged as a warning, run continues
- Dry-run logs `[dry-run] clear comment: filename.flac` for files that have a comment

## UI (`ui/main_window.py`)

- "Clear comment tags" checkbox added below the folder picker
- State saved to `config.json` via `AppConfig` (persists across sessions)
- Passed through `ReorganizeWorker` down to `reorganize()`

## AppConfig (`app_config.py`)

- New `clear_comments: bool` property, default `False`

## Testing

TDD throughout:
- Write audio files with a comment tag via mutagen in test fixtures
- Assert comment absent from output after live run with `clear_comments=True`
- Dry-run leaves file unchanged
- File with no comment: no error
- Unsupported/unreadable file: graceful skip with warning logged
