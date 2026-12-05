"""Batch Processing page."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QProgressBar,
    QPushButton, QTableWidgetItem,
)

from core.analysis import analyse_file, failed_record
from core.file_handler import CATEGORY_FILTERS, dedupe, human_size, scan_folder
from core.hash_engine import HashCancelled
from core.report_engine import write_individual_reports, write_report
from ui.base_page import BasePage
from ui.export_helper import build_context
from ui.widgets import Banner, Card, KeyValueTable, hand, make_primary, muted_label, section_label

STATUS_TEXT = {"queued": "Queued", "running": "Analysing…", "ok": "OK", "warning": "Warning", "error": "Error"}


class BatchProcessingPage(BasePage):
    def __init__(self, state):
        super().__init__(state, "Batch Processing",
                         "Analyse many files or whole folders, then export combined and individual reports. Read-only.",
                         with_picker=False)
        self.paths: list[str] = []
        self.status: dict[str, tuple[str, str]] = {}
        self._task = None
        self._records: list = []

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.b_files = hand(QPushButton("Add files…"))
        self.b_files.clicked.connect(self._add_files_dialog)
        self.b_folder = hand(QPushButton("Add folder…"))
        self.b_folder.clicked.connect(self.add_folder_dialog)
        self.chk_rec = QCheckBox("Include sub-folders")
        self.chk_rec.setChecked(True)
        self.filter = QComboBox()
        self.filter.addItems(CATEGORY_FILTERS)
        self.filter.setToolTip("Applies when adding a folder.")
        self.b_remove = hand(QPushButton("Remove selected"))
        self.b_remove.clicked.connect(self._remove_selected)
        self.b_clear = hand(QPushButton("Clear list"))
        self.b_clear.clicked.connect(self._clear)
        for w in (self.b_files, self.b_folder, self.chk_rec, self.filter, self.b_remove, self.b_clear):
            bar.addWidget(w)
        bar.addStretch(1)
        self.body.addLayout(bar)

        self.table = KeyValueTable(["File", "Size", "Status", "Details"])
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        for i, w in enumerate((420, 90, 100)):
            self.table.setColumnWidth(i, w)
        self.body.addWidget(self.table, 1)
        self.summary = muted_label("No files queued. Add files or a folder, or drag & drop them onto this window.")
        self.body.addWidget(self.summary)

        run = QHBoxLayout()
        self.chk_legacy = QCheckBox("Also MD5 / SHA-1 (legacy)")
        self.b_start = make_primary(QPushButton("Start analysis"))
        self.b_start.clicked.connect(self._start)
        self.b_cancel = hand(QPushButton("Cancel"))
        self.b_cancel.setEnabled(False)
        self.b_cancel.clicked.connect(self._cancel)
        self.progress = QProgressBar()
        self.progress.setValue(0)
        run.addWidget(self.chk_legacy)
        run.addWidget(self.b_start)
        run.addWidget(self.b_cancel)
        run.addWidget(self.progress, 1)
        self.body.addLayout(run)
        self.body.addWidget(muted_label("SHA-256 is calculated for every file (needed for evidence integrity)."))

        self.body.addWidget(section_label("Reports"))
        card = Card()
        g = QGridLayout(card)
        g.setContentsMargins(14, 12, 14, 12)
        g.setHorizontalSpacing(14)
        g.addWidget(QLabel("Combined report:"), 0, 0)
        self.comb = {fmt: QCheckBox(fmt.upper()) for fmt in ("csv", "json", "html", "txt", "pdf")}
        self.comb["csv"].setChecked(True)
        self.comb["json"].setChecked(True)
        for i, cb in enumerate(self.comb.values(), 1):
            g.addWidget(cb, 0, i)
        g.addWidget(QLabel("Individual reports:"), 1, 0)
        self.indiv = {fmt: QCheckBox(fmt.upper()) for fmt in ("txt", "html", "json", "csv")}
        for i, cb in enumerate(self.indiv.values(), 1):
            g.addWidget(cb, 1, i)
        g.addWidget(QLabel("Output folder:"), 2, 0)
        self.out = QLineEdit(self.state.export_dir())
        g.addWidget(self.out, 2, 1, 1, 4)
        b = hand(QPushButton("Browse…"))
        b.clicked.connect(self._browse_out)
        g.addWidget(b, 2, 5)
        self.b_gen = make_primary(QPushButton("Generate reports"))
        self.b_gen.clicked.connect(self._generate)
        self.b_gen.setEnabled(False)
        g.addWidget(self.b_gen, 3, 0)
        self.b_open = hand(QPushButton("Open output folder"))
        self.b_open.setEnabled(False)
        self.b_open.clicked.connect(self._open_out)
        g.addWidget(self.b_open, 3, 1, 1, 2)
        g.setColumnStretch(4, 1)
        self.body.addWidget(card)
        self.result_banner = Banner("", "ok")
        self.result_banner.setVisible(False)
        self.body.addWidget(self.result_banner)
        self._last_out = ""

    # ------------------------------------------------------------- queue
    def add_paths(self, paths: list[str]) -> None:
        files, folders = [], []
        for p in paths:
            (folders if os.path.isdir(p) else files).append(p)
        if files:
            self._add_files(files)
        for f in folders:
            self._scan(f)

    def _add_files_dialog(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "Add files to the batch", self.state.start_dir(), "All files (*.*)")
        if paths:
            self.state.remember_dir(paths[0])
            self._add_files(paths)

    def add_folder_dialog(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Add a folder to the batch", self.state.start_dir())
        if d:
            self.state.remember_dir(d)
            self._scan(d)

    def _scan(self, folder: str) -> None:
        self.summary.setText(f"Scanning {folder} …")
        rec, cat = self.chk_rec.isChecked(), self.filter.currentText()

        def job(progress, cancel, f):
            return [str(p) for p in scan_folder(f, recursive=rec, category=cat, cancelled=cancel.is_set)]

        self.state.tasks.submit(job, folder, on_result=self._add_files,
                                on_error=lambda m: QMessageBox.warning(self, "Scan failed", m))

    def _add_files(self, files: list[str]) -> None:
        if self._task:
            self.state.message.emit("Cannot change the queue while an analysis is running.")
            return
        existing = {os.path.normcase(os.path.abspath(p)) for p in self.paths}
        added = 0
        for p in dedupe(files):
            if os.path.normcase(os.path.abspath(p)) not in existing and os.path.isfile(p):
                self.paths.append(p)
                self.status[p] = ("queued", "")
                added += 1
        self._refresh_table()
        self.state.message.emit(f"{added} file(s) added to the batch queue")

    def _remove_selected(self) -> None:
        if self._task:
            return
        rows = sorted({i.row() for i in self.table.selectedItems()}, reverse=True)
        for r in rows:
            if 0 <= r < len(self.paths):
                self.status.pop(self.paths.pop(r), None)
        self._refresh_table()

    def _clear(self) -> None:
        if self._task:
            return
        self.paths.clear()
        self.status.clear()
        self._records = []
        self.b_gen.setEnabled(False)
        self._refresh_table()

    def _refresh_table(self) -> None:
        rows = []
        for p in self.paths:
            st, msg = self.status.get(p, ("queued", ""))
            try:
                size = human_size(os.path.getsize(p))
            except OSError:
                size = "?"
            rows.append((p, size, STATUS_TEXT[st], msg))
        self.table.set_rows(rows)
        counts = {k: sum(1 for p in self.paths if self.status.get(p, ("queued",))[0] == k) for k in STATUS_TEXT}
        self.summary.setText(
            f"{len(self.paths)} file(s) queued" if not self.paths else
            f"{len(self.paths)} file(s)  ·  OK {counts['ok']}  ·  warnings {counts['warning']}  ·  errors {counts['error']}")

    # ------------------------------------------------------------- run
    def _start(self) -> None:
        if not self.paths:
            QMessageBox.information(self, "Batch", "Add files or a folder first.")
            return
        if not self.state.engine_status.found:
            QMessageBox.warning(self, "ExifTool not found", "Set the ExifTool location in Settings first.")
            return
        for p in self.paths:
            self.status[p] = ("queued", "")
        self._refresh_table()
        algos = ["sha256", "md5", "sha1"] if self.chk_legacy.isChecked() else ["sha256"]
        engine = self.state.engine
        paths = list(self.paths)

        def job(progress, cancel, plist, al):
            out = []
            total = len(plist)
            for i, p in enumerate(plist):
                if cancel.is_set():
                    break
                progress(i, total, f"{i}\trunning\t")
                try:
                    rec = analyse_file(engine, p, al, verify_after=False, cancelled=cancel.is_set)
                except HashCancelled:
                    break
                except Exception as exc:  # noqa: BLE001 - recorded per file
                    rec = failed_record(p, f"{type(exc).__name__}: {exc}")
                out.append(rec)
                progress(i + 1, total, f"{i}\t{rec.status}\t{rec.message}")
            return out

        self._set_running(True)
        self._task = self.state.tasks.submit(job, paths, algos, on_result=self._done, on_error=self._failed,
                                             on_progress=self._progress, on_finished=lambda: None)

    def _set_running(self, on: bool) -> None:
        for w in (self.b_start, self.b_files, self.b_folder, self.b_remove, self.b_clear, self.b_gen):
            w.setEnabled(not on)
        self.b_cancel.setEnabled(on)
        if on:
            self.progress.setRange(0, 100)
            self.progress.setValue(0)

    def _progress(self, done: int, total: int, message: str) -> None:
        if total:
            self.progress.setValue(int(done * 100 / total))
            self.progress.setFormat(f"{done} / {total}  (%p%)")
        parts = message.split("\t", 2)
        if len(parts) == 3 and parts[0].isdigit():
            idx, st, msg = int(parts[0]), parts[1], parts[2]
            if 0 <= idx < len(self.paths):
                self.status[self.paths[idx]] = (st, msg)
                self.table.setItem(idx, 2, self._item(STATUS_TEXT.get(st, st)))
                self.table.setItem(idx, 3, self._item(msg))
                self.table.scrollToItem(self.table.item(idx, 0))

    @staticmethod
    def _item(text: str):
        return QTableWidgetItem(text)

    def _done(self, records: list) -> None:
        self._task = None
        self._set_running(False)
        self._records = records
        self.state.set_batch_records(records)
        self._refresh_table()
        self.b_gen.setEnabled(bool(records))
        self.b_cancel.setEnabled(False)
        self.progress.setFormat(f"Finished: {len(records)} of {len(self.paths)} analysed")
        self.state.message.emit(f"Batch finished: {len(records)} of {len(self.paths)} files analysed")

    def _failed(self, message: str) -> None:
        self._task = None
        self._set_running(False)
        QMessageBox.critical(self, "Batch failed", message)

    def _cancel(self) -> None:
        if self._task:
            self._task.cancel()
            self.state.message.emit("Cancelling after the current file…")

    # ------------------------------------------------------------- reports
    def _browse_out(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Choose output folder", self.out.text() or self.state.export_dir())
        if d:
            self.out.setText(d)

    def _out_inside_evidence(self, out: str) -> bool:
        o = os.path.normcase(os.path.abspath(out))
        for rec in self._records:
            parent = os.path.normcase(os.path.dirname(os.path.abspath(rec.path)))
            if o == parent or o.startswith(parent + os.sep):
                return True
        return False

    def _generate(self) -> None:
        if not self._records:
            return
        comb = [f for f, cb in self.comb.items() if cb.isChecked()]
        indiv = [f for f, cb in self.indiv.items() if cb.isChecked()]
        if not comb and not indiv:
            QMessageBox.information(self, "Reports", "Choose at least one report format.")
            return
        base = self.out.text().strip()
        if not base:
            QMessageBox.warning(self, "Reports", "Choose an output folder.")
            return
        if self._out_inside_evidence(base):
            QMessageBox.warning(self, "Output folder not allowed",
                                "The output folder is inside a folder containing evidence files. Choose a separate "
                                "location so evidence folders stay untouched.")
            return
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        folder = Path(base) / f"EFS_Batch_{stamp}"
        ctx = build_context(self.state, notes=f"Batch analysis of {len(self._records)} file(s).")
        records = list(self._records)
        text_comb = [f for f in comb if f != "pdf"]

        def job(progress, cancel, folder_, tc, ind):
            written = []
            for fmt in tc:
                written.append(write_report(Path(folder_) / f"combined_report.{fmt}", fmt, records, ctx))
            if ind:
                written += write_individual_reports(Path(folder_) / "individual", ind, records, ctx,
                                                    progress=lambda d, t: progress(d, t, "Writing reports"))
            return [str(w) for w in written]

        self.b_gen.setEnabled(False)
        self._pending_pdf = "pdf" in comb
        self._folder = folder
        self._ctx = ctx
        self.state.tasks.submit(job, str(folder), text_comb, indiv, on_result=self._reports_done,
                                on_error=self._reports_failed)

    def _reports_failed(self, message: str) -> None:
        self.b_gen.setEnabled(True)
        QMessageBox.critical(self, "Report generation failed", message)

    def _reports_done(self, written: list) -> None:
        count = len(written)
        if self._pending_pdf:
            QGuiApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                write_report(self._folder / "combined_report.pdf", "pdf", self._records, self._ctx)
                count += 1
            except Exception as exc:  # noqa: BLE001
                QMessageBox.warning(self, "PDF not created", f"{type(exc).__name__}: {exc}")
            finally:
                QGuiApplication.restoreOverrideCursor()
        self.b_gen.setEnabled(True)
        self._last_out = str(self._folder)
        self.b_open.setEnabled(True)
        self.result_banner.show_message(f"{count} report file(s) written to {self._last_out}", "ok")
        self.state.settings.set("export_dir", self.out.text().strip())
        self.state.message.emit(f"{count} report file(s) written")

    def _open_out(self) -> None:
        if self._last_out and os.path.isdir(self._last_out):
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._last_out))
