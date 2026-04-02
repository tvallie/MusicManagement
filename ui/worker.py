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
