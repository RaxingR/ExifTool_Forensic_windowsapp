"""Shared application state (settings, engine, history, current evidence record)."""
from __future__ import annotations

import logging
import os
from typing import Optional

from PySide6.QtCore import QObject, Signal

from core.analysis import analyse_file
from core.exiftool_engine import EngineStatus, ExifToolEngine
from core.file_handler import FileError, validate_file
from core.history_db import HistoryDB
from core.models import AnalysisRecord
from core.settings_store import Settings
from ui.workers import TaskManager

log = logging.getLogger("efs.state")


class AppState(QObject):
    engine_changed = Signal()
    loading_started = Signal(str)
    loading_progress = Signal(int, int, str)
    record_loaded = Signal(object)
    load_failed = Signal(str)
    history_changed = Signal()
    session_count_changed = Signal(int)
    theme_changed = Signal(str)
    batch_changed = Signal()
    message = Signal(str)

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.settings = Settings()
        self.engine = ExifToolEngine(self.settings.get("exiftool_path"),
                                     timeout=int(self.settings.get("exiftool_timeout") or 120))
        self.engine_status: EngineStatus = EngineStatus(message="Engine not checked yet.")
        self.db = HistoryDB()
        self.tasks = TaskManager(self)
        self.current_record: Optional[AnalysisRecord] = None
        self.batch_records: list[AnalysisRecord] = []
        self.session_count = 0
        self._loading = False

    # ------------------------------------------------------------- engine
    def refresh_engine(self) -> EngineStatus:
        self.engine.set_configured_path(self.settings.get("exiftool_path"))
        self.engine.timeout = int(self.settings.get("exiftool_timeout") or 120)
        self.engine_status = self.engine.check()
        self.engine_changed.emit()
        return self.engine_status

    # -------------------------------------------------------------- paths
    def start_dir(self) -> str:
        d = self.settings.get("last_dir") or ""
        return d if d and os.path.isdir(d) else os.path.expanduser("~")

    def remember_dir(self, path: str) -> None:
        folder = path if os.path.isdir(path) else os.path.dirname(path)
        if folder and os.path.isdir(folder):
            self.settings.set("last_dir", folder)

    def export_dir(self) -> str:
        d = self.settings.get("export_dir") or ""
        return d if d and os.path.isdir(d) else self.start_dir()

    def algorithms(self) -> list[str]:
        return ["sha256", "md5", "sha1"] if self.settings.get("legacy_hashes_in_analysis") else ["sha256"]

    # ----------------------------------------------------------- analysis
    @property
    def busy(self) -> bool:
        return self._loading

    def load_file(self, path: str) -> None:
        if self._loading:
            self.message.emit("An analysis is already running; please wait for it to finish.")
            return
        try:
            p = validate_file(path)
        except FileError as exc:
            self.load_failed.emit(str(exc))
            return
        if not self.engine_status.found:
            self.load_failed.emit("ExifTool was not found. Open Settings and set the location of exiftool.exe.")
            return
        self._loading = True
        self.remember_dir(str(p))
        self.loading_started.emit(str(p))
        verify = bool(self.settings.get("verify_integrity"))
        algos = self.algorithms()

        def job(progress, cancel_event, file_path):
            return analyse_file(self.engine, file_path, algos, verify_after=verify,
                                progress=progress, cancelled=cancel_event.is_set)

        self.tasks.submit(job, str(p), on_result=self._on_loaded, on_error=self._on_failed,
                          on_progress=self.loading_progress.emit, on_finished=self._on_finished)

    def _on_loaded(self, rec: AnalysisRecord) -> None:
        self.current_record = rec
        self.session_count += 1
        self.settings.add_recent(rec.path)
        self.db.add(rec)
        self.record_loaded.emit(rec)
        self.session_count_changed.emit(self.session_count)
        self.history_changed.emit()
        if rec.status != "ok":
            self.message.emit(f"{rec.name}: {rec.message}")
        else:
            self.message.emit(f"Analysed {rec.name} ({rec.result.tag_count} tags)")

    def _on_failed(self, message: str) -> None:
        log.error("Analysis failed: %s", message)
        self.load_failed.emit(message)

    def _on_finished(self) -> None:
        self._loading = False

    # -------------------------------------------------------------- batch
    def set_batch_records(self, records: list[AnalysisRecord]) -> None:
        self.batch_records = list(records)
        self.batch_changed.emit()
