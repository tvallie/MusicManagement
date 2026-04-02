from __future__ import annotations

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

    @property
    def clear_comments(self) -> bool:
        return bool(self._data.get("clear_comments", False))

    @clear_comments.setter
    def clear_comments(self, value: bool):
        self._data["clear_comments"] = value

    def save(self):
        self._path.write_text(json.dumps(self._data, indent=2))
