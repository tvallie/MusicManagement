# Music Reorganizer GUI Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a native macOS PyQt6 GUI wrapping the music reorganizer script with a wizard-style single-window flow: folder selection → dry-run preview → live run.

**Architecture:** Core logic lives in `reorganize_music.py` (no sys.argv, no hardcoded paths, accepts a callback). The GUI (`ui/main_window.py`) runs that logic in a `QThread` so output streams live into a log pane. A `config.json` persists the user's default folder across sessions.

**Tech Stack:** Python 3, PyQt6, pathlib, shutil, json, pytest

---

### Task 1: Project scaffolding

**Files:**
- Create: `.gitignore`
- Create: `requirements.txt`
- Create: `tests/__init__.py`

**Step 1: Create `.gitignore`**

```
config.json
__pycache__/
*.pyc
.pytest_cache/
.venv/
```

**Step 2: Create `requirements.txt`**

```
PyQt6>=6.6.0
pytest>=8.0.0
```

**Step 3: Create empty `tests/__init__.py`** (empty file)

**Step 4: Set up venv and install**

```bash
cd /Users/todd/CodingProjects/MusicManagement
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Expected: PyQt6 and pytest install cleanly.

**Step 5: Commit**

```bash
git add .gitignore requirements.txt tests/
git commit -m "chore: scaffold project structure"
```

---

### Task 2: Core logic module

Extract the reorganize logic from the original script into a clean, testable module.

**Files:**
- Create: `reorganize_music.py`
- Create: `tests/test_reorganize_music.py`

**Step 1: Write the failing tests**

Create `tests/test_reorganize_music.py`:

```python
import pytest
from pathlib import Path
from reorganize_music import reorganize


def make_flat_structure(tmp_path):
    folder = tmp_path / "The Cure - Disintegration"
    folder.mkdir()
    (folder / "The Cure - Disintegration - 01 Plainsong.flac").touch()
    (folder / "The Cure - Disintegration - 02 Pictures of You.flac").touch()
    (folder / "cover.jpg").touch()
    return folder


def test_dry_run_does_not_move_files(tmp_path):
    make_flat_structure(tmp_path)
    logs = []
    reorganize(tmp_path, dry_run=True, callback=logs.append)
    assert (tmp_path / "The Cure - Disintegration").exists()
    assert not (tmp_path / "The Cure" / "Disintegration").exists()


def test_dry_run_logs_expected_output(tmp_path):
    make_flat_structure(tmp_path)
    logs = []
    reorganize(tmp_path, dry_run=True, callback=logs.append)
    combined = "\n".join(logs)
    assert "The Cure" in combined
    assert "Disintegration" in combined


def test_live_run_creates_nested_structure(tmp_path):
    make_flat_structure(tmp_path)
    reorganize(tmp_path, dry_run=False, callback=lambda _: None)
    dest = tmp_path / "The Cure" / "Disintegration"
    assert dest.exists()
    assert (dest / "01 Plainsong.flac").exists()
    assert (dest / "02 Pictures of You.flac").exists()


def test_live_run_renames_cover(tmp_path):
    make_flat_structure(tmp_path)
    reorganize(tmp_path, dry_run=False, callback=lambda _: None)
    assert (tmp_path / "The Cure" / "Disintegration" / "folder.jpg").exists()


def test_live_run_archives_original_folder(tmp_path):
    make_flat_structure(tmp_path)
    reorganize(tmp_path, dry_run=False, callback=lambda _: None)
    assert (tmp_path / "_archive" / "The Cure - Disintegration").exists()
    assert not (tmp_path / "The Cure - Disintegration").exists()


def test_skips_folder_without_separator(tmp_path):
    (tmp_path / "NoSeparatorHere").mkdir()
    logs = []
    reorganize(tmp_path, dry_run=False, callback=logs.append)
    combined = "\n".join(logs)
    assert "skipping" in combined.lower() or "skip" in combined.lower()


def test_skips_already_processed_destination(tmp_path):
    make_flat_structure(tmp_path)
    dest = tmp_path / "The Cure" / "Disintegration"
    dest.mkdir(parents=True)
    logs = []
    reorganize(tmp_path, dry_run=False, callback=logs.append)
    combined = "\n".join(logs)
    assert "skip" in combined.lower() or "exist" in combined.lower()


def test_skips_reserved_dirs(tmp_path):
    (tmp_path / "_archive").mkdir()
    (tmp_path / "py").mkdir()
    (tmp_path / "requirements").mkdir()
    logs = []
    reorganize(tmp_path, dry_run=False, callback=logs.append)
    combined = "\n".join(logs)
    assert "_archive" not in combined
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/test_reorganize_music.py -v
```

Expected: All fail with `ModuleNotFoundError: No module named 'reorganize_music'`

**Step 3: Create `reorganize_music.py`**

```python
"""
reorganize_music.py

Core reorganization logic. No sys.argv, no hardcoded paths.

CLI usage:
    python3 reorganize_music.py /path/to/music [--dry-run]

GUI/programmatic usage:
    from reorganize_music import reorganize
    reorganize(Path("/path/to/music"), dry_run=True, callback=print)
"""

import shutil
from pathlib import Path
from typing import Callable

SKIP_DIRS  = {"_archive", "requirements", "py"}
AUDIO_EXTS = {".flac", ".mp3", ".aiff", ".m4a", ".wav"}


def reorganize(base_dir: Path, dry_run: bool, callback: Callable[[str], None]) -> None:
    archive_dir = base_dir / "_archive"
    prefix_tag = "[dry-run] " if dry_run else ""

    if not dry_run:
        archive_dir.mkdir(exist_ok=True)

    folders = sorted(
        f for f in base_dir.iterdir()
        if f.is_dir() and f.name not in SKIP_DIRS
    )

    if not folders:
        callback("No folders found to process.")
        return

    for folder in folders:
        parts = folder.name.split(" - ", 1)
        if len(parts) != 2:
            callback(f"Skipping (no ' - ' separator): {folder.name}")
            continue

        band_name, album_name = parts
        dest_dir    = base_dir / band_name / album_name
        archive_dst = archive_dir / folder.name

        if dest_dir.exists():
            callback(f"Already exists, skipping: {band_name} / {album_name}")
            continue

        callback(f"{prefix_tag}Processing: {folder.name}")
        callback(f"{prefix_tag}  -> {band_name} / {album_name}")

        if not dry_run:
            dest_dir.mkdir(parents=True, exist_ok=True)

        name_prefix = folder.name + " - "

        for f in sorted(folder.iterdir()):
            if f.stem.lower() == "cover" and f.suffix.lower() in {".jpg", ".jpeg", ".png"}:
                callback(f"{prefix_tag}  copy  {f.name}  ->  folder.jpg")
                if not dry_run:
                    shutil.copy2(f, dest_dir / "folder.jpg")
            elif f.suffix.lower() in AUDIO_EXTS:
                new_name = f.name[len(name_prefix):] if f.name.startswith(name_prefix) else f.name
                callback(f"{prefix_tag}  copy  {f.name}")
                callback(f"{prefix_tag}     ->  {new_name}")
                if not dry_run:
                    shutil.copy2(f, dest_dir / new_name)
            else:
                callback(f"{prefix_tag}  skip  {f.name}")

        callback(f"{prefix_tag}  archive -> _archive/{folder.name}")
        if not dry_run:
            shutil.move(str(folder), str(archive_dst))

        callback(f"Done: {band_name} / {album_name}")

    callback("\nDry run complete - no files were changed." if dry_run else "\nDone.")


if __name__ == "__main__":
    import argparse
    from pathlib import Path as _Path
    parser = argparse.ArgumentParser()
    parser.add_argument("base_dir", nargs="?", default=".")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    reorganize(_Path(args.base_dir), dry_run=args.dry_run, callback=print)
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_reorganize_music.py -v
```

Expected: All 9 tests PASS.

**Step 5: Commit**

```bash
git add reorganize_music.py tests/test_reorganize_music.py
git commit -m "feat: extract core logic into reorganize_music.py with tests"
```

---

### Task 3: Config persistence

**Files:**
- Create: `app_config.py`
- Create: `tests/test_app_config.py`

**Step 1: Write failing tests**

Create `tests/test_app_config.py`:

```python
import json
from pathlib import Path
from app_config import AppConfig


def test_default_base_dir_is_none_when_no_config(tmp_path):
    cfg = AppConfig(config_path=tmp_path / "config.json")
    assert cfg.base_dir is None


def test_save_and_reload_base_dir(tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg = AppConfig(config_path=cfg_path)
    cfg.base_dir = Path("/some/music/folder")
    cfg.save()
    cfg2 = AppConfig(config_path=cfg_path)
    assert cfg2.base_dir == Path("/some/music/folder")


def test_config_file_is_valid_json(tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg = AppConfig(config_path=cfg_path)
    cfg.base_dir = Path("/music")
    cfg.save()
    data = json.loads(cfg_path.read_text())
    assert data["base_dir"] == "/music"


def test_handles_missing_key_gracefully(tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text("{}")
    cfg = AppConfig(config_path=cfg_path)
    assert cfg.base_dir is None
```

**Step 2: Run to verify they fail**

```bash
pytest tests/test_app_config.py -v
```

Expected: All fail with `ModuleNotFoundError`

**Step 3: Create `app_config.py`**

```python
import json
from pathlib import Path

_DEFAULT_CONFIG_PATH = Path(__file__).parent / "config.json"


class AppConfig:
    def __init__(self, config_path: Path = _DEFAULT_CONFIG_PATH):
        self._path = config_path
        self._data: dict = {}
        self._load()

    def _load(self):
        if self._path.exists():
            try:
                self._data = json.loads(self._path.read_text())
            except (json.JSONDecodeError, OSError):
                self._data = {}

    @property
    def base_dir(self) -> Path | None:
        val = self._data.get("base_dir")
        return Path(val) if val else None

    @base_dir.setter
    def base_dir(self, path: "Path | None"):
        self._data["base_dir"] = str(path) if path else None

    def save(self):
        self._path.write_text(json.dumps(self._data, indent=2))
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_app_config.py -v
```

Expected: All 4 PASS.

**Step 5: Commit**

```bash
git add app_config.py tests/test_app_config.py
git commit -m "feat: add AppConfig for persisting base_dir"
```

---

### Task 4: Worker thread

**Files:**
- Create: `ui/__init__.py` (empty)
- Create: `ui/worker.py`

No unit tests for QThread — requires a running QApplication. Verified via smoke test in Task 6.

**Step 1: Create `ui/__init__.py`** (empty file)

**Step 2: Create `ui/worker.py`**

```python
from pathlib import Path
from PyQt6.QtCore import QThread, pyqtSignal
from reorganize_music import reorganize


class ReorganizeWorker(QThread):
    log_line = pyqtSignal(str)
    finished = pyqtSignal(bool)
    error    = pyqtSignal(str)

    def __init__(self, base_dir: Path, dry_run: bool):
        super().__init__()
        self._base_dir = base_dir
        self._dry_run  = dry_run

    def run(self):
        try:
            reorganize(
                self._base_dir,
                dry_run=self._dry_run,
                callback=lambda msg: self.log_line.emit(msg),
            )
            self.finished.emit(True)
        except Exception as exc:
            self.error.emit(str(exc))
            self.finished.emit(False)
```

**Step 3: Commit**

```bash
git add ui/__init__.py ui/worker.py
git commit -m "feat: add ReorganizeWorker QThread"
```

---

### Task 5: Main window

**Files:**
- Create: `ui/main_window.py`

**Step 1: Create `ui/main_window.py`**

```python
from pathlib import Path
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit,
    QFileDialog, QMessageBox, QStatusBar,
)
from PyQt6.QtGui import QFont

from app_config import AppConfig
from ui.worker import ReorganizeWorker


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._config = AppConfig()
        self._worker: ReorganizeWorker | None = None
        self._preview_done = False

        self.setWindowTitle("Music Reorganizer")
        self.setMinimumWidth(600)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        # Section 1: Folder
        layout.addWidget(self._bold_label("1. Choose Folder"))
        folder_row = QHBoxLayout()
        self._folder_field = QLineEdit()
        self._folder_field.setPlaceholderText("Select your music folder...")
        if self._config.base_dir:
            self._folder_field.setText(str(self._config.base_dir))
        self._folder_field.textChanged.connect(self._on_folder_changed)
        folder_row.addWidget(self._folder_field)
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse)
        folder_row.addWidget(browse_btn)
        layout.addLayout(folder_row)

        # Section 2: Preview
        layout.addWidget(self._bold_label("2. Preview"))
        self._preview_btn = QPushButton("Preview (dry run)")
        self._preview_btn.clicked.connect(self._run_preview)
        layout.addWidget(self._preview_btn)

        self._log = QTextEdit()
        self._log.setReadOnly(True)
        self._log.setFont(QFont("Menlo", 12))
        self._log.setMinimumHeight(300)
        layout.addWidget(self._log)

        # Section 3: Run
        layout.addWidget(self._bold_label("3. Run for Real"))
        self._run_btn = QPushButton("Run for Real")
        self._run_btn.setEnabled(False)
        self._run_btn.clicked.connect(self._run_live)
        layout.addWidget(self._run_btn)

        self.setStatusBar(QStatusBar())

    def _bold_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        font = lbl.font()
        font.setBold(True)
        lbl.setFont(font)
        return lbl

    def _browse(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select Music Folder",
            str(self._config.base_dir or Path.home()),
        )
        if folder:
            self._folder_field.setText(folder)

    def _on_folder_changed(self, text: str):
        p = Path(text)
        if p.is_dir():
            self._config.base_dir = p
            self._config.save()
        self._preview_done = False
        self._run_btn.setEnabled(False)
        self._log.clear()

    def _current_dir(self) -> Path | None:
        text = self._folder_field.text().strip()
        if not text:
            return None
        p = Path(text)
        return p if p.is_dir() else None

    def _validate_folder(self) -> bool:
        if self._current_dir() is None:
            QMessageBox.warning(self, "Invalid Folder",
                                "Please select a valid folder before continuing.")
            return False
        return True

    def _run_preview(self):
        if not self._validate_folder():
            return
        self._log.clear()
        self._preview_done = False
        self._run_btn.setEnabled(False)
        self._start_worker(dry_run=True)

    def _run_live(self):
        if not self._validate_folder():
            return
        self._log.append("\n--- Running for real ---\n")
        self._start_worker(dry_run=False)

    def _start_worker(self, dry_run: bool):
        self._preview_btn.setEnabled(False)
        self._run_btn.setEnabled(False)
        self.statusBar().showMessage("Running...")

        self._worker = ReorganizeWorker(self._current_dir(), dry_run=dry_run)
        self._worker.log_line.connect(self._append_log)
        self._worker.finished.connect(lambda ok: self._on_finished(ok, dry_run))
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _append_log(self, line: str):
        self._log.append(line)

    def _on_finished(self, success: bool, was_dry_run: bool):
        self._preview_btn.setEnabled(True)
        self.statusBar().showMessage("Done." if success else "Finished with errors.")
        if was_dry_run and success:
            self._preview_done = True
            self._run_btn.setEnabled(True)

    def _on_error(self, message: str):
        QMessageBox.critical(self, "Error", f"An error occurred:\n\n{message}")
```

**Step 2: Commit**

```bash
git add ui/main_window.py
git commit -m "feat: implement MainWindow with streaming log and wizard flow"
```

---

### Task 6: Entry point and smoke test

**Files:**
- Create: `main.py`

**Step 1: Create `main.py`**

```python
import sys
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Music Reorganizer")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
```

**Step 2: Run all tests**

```bash
pytest tests/ -v
```

Expected: All 13 tests PASS.

**Step 3: Launch the app and smoke test manually**

```bash
source .venv/bin/activate
python3 main.py
```

Verify:
- Window opens at ~600px wide
- Browse... opens a folder picker
- Selecting a folder saves it (relaunch app, folder should be remembered)
- Preview streams output into log pane
- "Run for Real" is disabled until preview completes
- After preview, "Run for Real" becomes enabled
- Running for real appends to log (does not clear it)

**Step 4: Commit**

```bash
git add main.py
git commit -m "feat: add main.py entry point"
```

---

## Summary

| Task | Files | Tests |
|---|---|---|
| 1. Scaffolding | `.gitignore`, `requirements.txt` | none |
| 2. Core logic | `reorganize_music.py` | 9 tests |
| 3. Config | `app_config.py` | 4 tests |
| 4. Worker thread | `ui/worker.py` | none (smoke) |
| 5. Main window | `ui/main_window.py` | none (smoke) |
| 6. Entry point | `main.py` | smoke test |
