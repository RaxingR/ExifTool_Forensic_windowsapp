"""Small JSON settings store."""
from __future__ import annotations

import json
import logging
import os
import threading
from pathlib import Path
from typing import Any, Optional

from core.paths import data_dir

log = logging.getLogger("efs.settings")

DEFAULTS: dict[str, Any] = {
    "exiftool_path": "",
    "theme": "dark",
    "export_dir": "",
    "last_dir": "",
    "recent_files": [],
    "max_recent": 20,
    "legacy_hashes_in_analysis": False,
    "verify_integrity": True,
    "exiftool_timeout": 120,
    "investigator": "",
}


class Settings:
    def __init__(self, path: Optional[Path] = None):
        self._path = Path(path) if path else data_dir() / "settings.json"
        self._lock = threading.Lock()
        self._data: dict[str, Any] = dict(DEFAULTS)
        self._load()

    def _load(self) -> None:
        try:
            if self._path.is_file():
                loaded = json.loads(self._path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self._data.update({k: v for k, v in loaded.items() if k in DEFAULTS})
        except (OSError, ValueError) as exc:
            log.warning("Could not read settings (%s); using defaults", exc)

    def save(self) -> None:
        with self._lock:
            try:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                tmp = self._path.with_suffix(".tmp")
                tmp.write_text(json.dumps(self._data, indent=2, ensure_ascii=False), encoding="utf-8")
                os.replace(tmp, self._path)
            except OSError as exc:
                log.error("Could not save settings: %s", exc)

    def get(self, key: str) -> Any:
        return self._data.get(key, DEFAULTS.get(key))

    def set(self, key: str, value: Any, save: bool = True) -> None:
        if key not in DEFAULTS:
            raise KeyError(key)
        self._data[key] = value
        if save:
            self.save()

    # -- recent files ---------------------------------------------------
    def recent_files(self) -> list[str]:
        return list(self._data.get("recent_files") or [])

    def add_recent(self, path: str) -> None:
        items = [p for p in self.recent_files() if p != path]
        items.insert(0, path)
        limit = max(1, int(self.get("max_recent") or 20))
        self._data["recent_files"] = items[:limit]
        self.save()

    def clear_recent(self) -> None:
        self._data["recent_files"] = []
        self.save()
