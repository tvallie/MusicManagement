from __future__ import annotations

from pathlib import Path
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit,
    QFileDialog, QMessageBox, QStatusBar, QCheckBox,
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

        # Clear comments toggle
        self._clear_comments_cb = QCheckBox("Clear comment tags")
        self._clear_comments_cb.setChecked(self._config.clear_comments)
        self._clear_comments_cb.checkStateChanged.connect(self._on_clear_comments_changed)
        layout.addWidget(self._clear_comments_cb)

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

    def _on_clear_comments_changed(self, _state):
        self._config.clear_comments = self._clear_comments_cb.isChecked()
        self._config.save()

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

        self._worker = ReorganizeWorker(
            self._current_dir(),
            dry_run=dry_run,
            clear_comments=self._clear_comments_cb.isChecked(),
        )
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
