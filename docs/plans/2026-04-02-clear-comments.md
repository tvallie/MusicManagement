# Clear Comment Tags Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add an optional "Clear comment tags" checkbox that strips the comment metadata field from every audio file during a reorganize run.

**Architecture:** `mutagen` opens each copied audio file and removes the comment tag. `reorganize()` gets a `clear_comments: bool = False` parameter. The checkbox state is persisted in `config.json` via `AppConfig` and passed through `ReorganizeWorker` to `reorganize()`.

**Tech Stack:** Python 3, mutagen, PyQt6, pytest

---

### Task 1: Add mutagen dependency

**Files:**
- Modify: `requirements.txt`

**Step 1: Add mutagen to requirements.txt**

```
PyQt6>=6.6.0
pytest>=8.0.0
pyinstaller>=6.0.0
mutagen>=1.47.0
```

**Step 2: Install it**

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

Expected: `Successfully installed mutagen-...`

**Step 3: Verify import works**

```bash
python3 -c "import mutagen; print(mutagen.version_string)"
```

Expected: prints a version string, no error.

**Step 4: Commit**

```bash
git add requirements.txt
git commit -m "chore: add mutagen dependency"
```

---

### Task 2: Add clear_comments to AppConfig

**Files:**
- Modify: `tests/test_app_config.py`
- Modify: `app_config.py`

**Step 1: Write the failing tests**

Add to `tests/test_app_config.py`:

```python
def test_clear_comments_defaults_to_false(tmp_path):
    cfg = AppConfig(config_path=tmp_path / "config.json")
    assert cfg.clear_comments is False


def test_clear_comments_persists(tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg = AppConfig(config_path=cfg_path)
    cfg.clear_comments = True
    cfg.save()
    cfg2 = AppConfig(config_path=cfg_path)
    assert cfg2.clear_comments is True
```

**Step 2: Run to verify they fail**

```bash
pytest tests/test_app_config.py::test_clear_comments_defaults_to_false tests/test_app_config.py::test_clear_comments_persists -v
```

Expected: `AttributeError: 'AppConfig' object has no attribute 'clear_comments'`

**Step 3: Add clear_comments property to `app_config.py`**

Add after the `base_dir` setter:

```python
@property
def clear_comments(self) -> bool:
    return bool(self._data.get("clear_comments", False))

@clear_comments.setter
def clear_comments(self, value: bool):
    self._data["clear_comments"] = value
```

**Step 4: Run to verify they pass**

```bash
pytest tests/test_app_config.py -v
```

Expected: All 6 PASS.

**Step 5: Commit**

```bash
git add app_config.py tests/test_app_config.py
git commit -m "feat: add clear_comments to AppConfig"
```

---

### Task 3: Core logic — _clear_comment helper and reorganize() parameter

**Files:**
- Modify: `tests/test_reorganize_music.py`
- Modify: `reorganize_music.py`

**Step 1: Write the failing tests**

Add to `tests/test_reorganize_music.py`:

```python
from mutagen.flac import FLAC as MutagenFLAC


def make_flac_with_comment(path: Path, comment: str = "unwanted") -> None:
    """Create a minimal FLAC file with a COMMENT tag for testing."""
    f = MutagenFLAC()
    f["COMMENT"] = [comment]
    f.save(str(path))


def test_clear_comments_removes_comment_from_flac(tmp_path):
    folder = tmp_path / "Pearl Jam - Ten"
    folder.mkdir()
    make_flac_with_comment(folder / "Pearl Jam - Ten - 01 Once.flac")
    reorganize(tmp_path, dry_run=False, clear_comments=True, callback=lambda _: None)
    dest = tmp_path / "Pearl Jam" / "Ten" / "01 Once.flac"
    tags = MutagenFLAC(str(dest))
    assert "COMMENT" not in tags


def test_clear_comments_false_preserves_comment(tmp_path):
    folder = tmp_path / "Pearl Jam - Ten"
    folder.mkdir()
    make_flac_with_comment(folder / "Pearl Jam - Ten - 01 Once.flac", comment="keep me")
    reorganize(tmp_path, dry_run=False, clear_comments=False, callback=lambda _: None)
    dest = tmp_path / "Pearl Jam" / "Ten" / "01 Once.flac"
    tags = MutagenFLAC(str(dest))
    assert tags.get("COMMENT") == ["keep me"]


def test_dry_run_clear_comments_logs_but_does_not_modify_file(tmp_path):
    folder = tmp_path / "Pearl Jam - Ten"
    folder.mkdir()
    make_flac_with_comment(folder / "Pearl Jam - Ten - 01 Once.flac")
    logs = []
    reorganize(tmp_path, dry_run=True, clear_comments=True, callback=logs.append)
    assert "clear comment" in "\n".join(logs).lower()
    # Original file must be untouched
    orig = folder / "Pearl Jam - Ten - 01 Once.flac"
    assert "COMMENT" in MutagenFLAC(str(orig))


def test_clear_comments_no_error_when_no_comment_tag(tmp_path):
    folder = tmp_path / "Pearl Jam - Ten"
    folder.mkdir()
    f = MutagenFLAC()
    f.save(str(folder / "Pearl Jam - Ten - 01 Once.flac"))
    # Must complete without raising
    reorganize(tmp_path, dry_run=False, clear_comments=True, callback=lambda _: None)
    dest = tmp_path / "Pearl Jam" / "Ten" / "01 Once.flac"
    assert dest.exists()


def test_clear_comments_logs_warning_on_unreadable_file(tmp_path):
    folder = tmp_path / "Pearl Jam - Ten"
    folder.mkdir()
    # Empty file — mutagen will fail to parse it
    (folder / "Pearl Jam - Ten - 01 Once.flac").write_bytes(b"not audio")
    logs = []
    reorganize(tmp_path, dry_run=False, clear_comments=True, callback=logs.append)
    combined = "\n".join(logs)
    assert "warning" in combined.lower()
```

**Step 2: Run to verify they fail**

```bash
pytest tests/test_reorganize_music.py::test_clear_comments_removes_comment_from_flac tests/test_reorganize_music.py::test_clear_comments_false_preserves_comment tests/test_reorganize_music.py::test_dry_run_clear_comments_logs_but_does_not_modify_file tests/test_reorganize_music.py::test_clear_comments_no_error_when_no_comment_tag tests/test_reorganize_music.py::test_clear_comments_logs_warning_on_unreadable_file -v
```

Expected: All fail with `TypeError: reorganize() got an unexpected keyword argument 'clear_comments'`

**Step 3: Update `reorganize_music.py`**

Add `import mutagen` at the top (after `import shutil`):

```python
import mutagen
```

Add the `_clear_comment` helper before `reorganize()`:

```python
def _clear_comment(path: Path, callback: Callable[[str], None]) -> None:
    """Remove comment tag from an audio file. Logs a warning on failure."""
    try:
        audio = mutagen.File(str(path))
        if audio is None:
            callback(f"  warning: could not read tags from {path.name}")
            return
        changed = False
        if audio.tags:
            # Vorbis Comment (FLAC, OGG)
            for key in list(audio.tags.keys()):
                if key.upper() == "COMMENT":
                    del audio.tags[key]
                    changed = True
            # ID3 (MP3, AIFF, WAV)
            if hasattr(audio.tags, "delall"):
                if audio.tags.getall("COMM"):
                    audio.tags.delall("COMM")
                    changed = True
            # MP4 (M4A)
            if "©cmt" in audio.tags:
                del audio.tags["©cmt"]
                changed = True
        if changed:
            audio.save()
    except Exception as exc:
        callback(f"  warning: could not clear comment from {path.name}: {exc}")
```

Update the `reorganize()` signature:

```python
def reorganize(base_dir: Path, dry_run: bool, callback: Callable[[str], None], clear_comments: bool = False) -> None:
```

Inside the audio file copy block (find `elif f.suffix.lower() in AUDIO_EXTS:`), update the copy section:

```python
            elif f.suffix.lower() in AUDIO_EXTS:
                new_name = f.name[len(name_prefix):] if f.name.startswith(name_prefix) else f.name
                callback(f"{prefix_tag}  copy  {f.name}")
                callback(f"{prefix_tag}     ->  {new_name}")
                if not dry_run:
                    shutil.copy2(f, dest_dir / new_name)
                    if clear_comments:
                        _clear_comment(dest_dir / new_name, callback)
                elif clear_comments:
                    callback(f"{prefix_tag}  clear comment: {new_name}")
```

**Step 4: Run to verify all pass**

```bash
pytest tests/test_reorganize_music.py -v
```

Expected: All 19 PASS.

**Step 5: Commit**

```bash
git add reorganize_music.py tests/test_reorganize_music.py
git commit -m "feat: add clear_comments parameter to reorganize() with mutagen"
```

---

### Task 4: Wire clear_comments through worker and UI

**Files:**
- Modify: `ui/worker.py`
- Modify: `ui/main_window.py`

No unit tests for QThread/QWidget — verified via the running app.

**Step 1: Update `ui/worker.py`**

```python
from __future__ import annotations

from pathlib import Path
from PyQt6.QtCore import QThread, pyqtSignal
from reorganize_music import reorganize


class ReorganizeWorker(QThread):
    log_line = pyqtSignal(str)
    finished = pyqtSignal(bool)
    error    = pyqtSignal(str)

    def __init__(self, base_dir: Path, dry_run: bool, clear_comments: bool = False):
        super().__init__()
        self._base_dir       = base_dir
        self._dry_run        = dry_run
        self._clear_comments = clear_comments

    def run(self):
        try:
            reorganize(
                self._base_dir,
                dry_run=self._dry_run,
                clear_comments=self._clear_comments,
                callback=lambda msg: self.log_line.emit(msg),
            )
            self.finished.emit(True)
        except Exception as exc:
            self.error.emit(str(exc))
            self.finished.emit(False)
```

**Step 2: Update `ui/main_window.py`**

Add `QCheckBox` to the imports:

```python
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit,
    QFileDialog, QMessageBox, QStatusBar, QCheckBox,
)
```

In `__init__`, after the folder row layout and before the "Section 2: Preview" label, add:

```python
        # Clear comments toggle
        self._clear_comments_cb = QCheckBox("Clear comment tags")
        self._clear_comments_cb.setChecked(self._config.clear_comments)
        self._clear_comments_cb.checkStateChanged.connect(self._on_clear_comments_changed)
        layout.addWidget(self._clear_comments_cb)
```

Add the handler method:

```python
    def _on_clear_comments_changed(self, _state):
        self._config.clear_comments = self._clear_comments_cb.isChecked()
        self._config.save()
```

Update `_start_worker` to pass the checkbox state:

```python
    def _start_worker(self, dry_run: bool):
        self._preview_btn.setEnabled(False)
        self._run_btn.setEnabled(False)
        self.statusBar().showMessage("Running...")

        self._worker = ReorganizeWorker(
            self._current_dir(),
            dry_run=dry_run,
            clear_comments=self._clear_comments_cb.isChecked(),
        )
        self._worker.log_line.connect(self._append_log)
        self._worker.finished.connect(lambda ok: self._on_finished(ok, dry_run))
        self._worker.error.connect(self._on_error)
        self._worker.start()
```

**Step 3: Run full test suite**

```bash
pytest tests/ -v
```

Expected: All tests PASS.

**Step 4: Rebuild the app**

```bash
bash build_app.sh
```

Expected: `Done: dist/Music Reorganizer.app`

**Step 5: Commit**

```bash
git add ui/worker.py ui/main_window.py
git commit -m "feat: add Clear comment tags checkbox to UI"
```
