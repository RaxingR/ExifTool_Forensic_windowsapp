"""Background task plumbing so the GUI never blocks on hashing / ExifTool."""
from __future__ import annotations

import logging
import threading
from typing import Callable, Optional

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

log = logging.getLogger("efs.workers")


class _Signals(QObject):
    progress = Signal(int, int, str)
    result = Signal(object)
    error = Signal(str)
    finished = Signal()


class Task(QRunnable):
    """fn(progress, cancel_event, *args) runs on a worker thread."""

    def __init__(self, fn: Callable, *args):
        super().__init__()
        self.setAutoDelete(False)
        self.fn, self.args = fn, args
        self.signals = _Signals()
        self.cancel_event = threading.Event()

    def cancel(self) -> None:
        self.cancel_event.set()

    def run(self) -> None:
        try:
            def progress(done, total, message=""):
                self.signals.progress.emit(int(done), int(total), str(message))
            value = self.fn(progress, self.cancel_event, *self.args)
            self.signals.result.emit(value)
        except Exception as exc:  # noqa: BLE001 - surfaced to the UI
            log.exception("Background task failed")
            self.signals.error.emit(f"{type(exc).__name__}: {exc}")
        finally:
            self.signals.finished.emit()


class _Relay(QObject):
    """Lives in the GUI thread; guarantees callbacks run there."""

    def __init__(self, manager: "TaskManager", task: Task, on_result, on_error, on_progress, on_finished):
        super().__init__(manager)
        self._m, self._t = manager, task
        self._cb = (on_result, on_error, on_progress, on_finished)

    def _call(self, cb, *a):
        if cb:
            try:
                cb(*a)
            except Exception:  # noqa: BLE001
                log.exception("Task callback failed")

    @Slot(object)
    def on_result(self, value):
        self._call(self._cb[0], value)

    @Slot(str)
    def on_error(self, message):
        self._call(self._cb[1], message)

    @Slot(int, int, str)
    def on_progress(self, done, total, message):
        self._call(self._cb[2], done, total, message)

    @Slot()
    def on_finished(self):
        self._call(self._cb[3])
        self._m._release(self._t, self)


class TaskManager(QObject):
    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self._pool = QThreadPool.globalInstance()
        self._live: dict[Task, _Relay] = {}

    def submit(self, fn: Callable, *args, on_result=None, on_error=None, on_progress=None, on_finished=None) -> Task:
        task = Task(fn, *args)
        relay = _Relay(self, task, on_result, on_error, on_progress, on_finished)
        self._live[task] = relay
        task.signals.result.connect(relay.on_result)
        task.signals.error.connect(relay.on_error)
        task.signals.progress.connect(relay.on_progress)
        task.signals.finished.connect(relay.on_finished)
        self._pool.start(task)
        return task

    def cancel_all(self) -> None:
        for task in list(self._live):
            task.cancel()

    def wait_for_done(self, msecs: int = 3000) -> None:
        self._pool.waitForDone(msecs)

    def _release(self, task: Task, relay: _Relay) -> None:
        self._live.pop(task, None)
        relay.deleteLater()
