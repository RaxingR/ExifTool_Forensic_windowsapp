"""Report Generator page."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton,
    QSplitter, QTextBrowser, QVBoxLayout, QWidget,
)

from core.file_handler import safe_filename
from core.report_engine import FORMATS, render_html, write_report
from ui.base_page import BasePage
from ui.export_helper import build_context, export_records
from ui.widgets import Banner, Card, hand, make_primary, muted_label, section_label


class ReportGeneratorPage(BasePage):
    def __init__(self, state):
        super().__init__(state, "Report Generator",
                         "Professional forensic reports in TXT, CSV, JSON, HTML and PDF, with investigation notes and a limitations statement.",
                         with_picker=False)
        split = QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)

        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 10, 0)
        ll.setSpacing(10)
        card = Card()
        form = QFormLayout(card)
        form.setContentsMargins(14, 12, 14, 12)
        form.setHorizontalSpacing(14)
        self.source = QComboBox()
        self.case = QLineEdit()
        self.case.setPlaceholderText("e.g. CASE-2026-014")
        self.investigator = QLineEdit(state.settings.get("investigator") or "")
        self.fmt = QComboBox()
        for key, label in FORMATS.items():
            self.fmt.addItem(label, key)
        self.fmt.setCurrentIndex(list(FORMATS).index("html"))
        form.addRow("Report source", self.source)
        form.addRow("Case number", self.case)
        form.addRow("Investigator", self.investigator)
        form.addRow("Format", self.fmt)
        ll.addWidget(card)
        ll.addWidget(section_label("Investigation notes"))
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Observations, handling notes, chain-of-custody remarks… (included in the report)")
        ll.addWidget(self.notes, 1)
        row = QHBoxLayout()
        self.b_export = make_primary(QPushButton("Export…"))
        self.b_export.clicked.connect(self._export)
        self.b_all = hand(QPushButton("Export all formats…"))
        self.b_all.clicked.connect(self._export_all)
        self.b_prev = hand(QPushButton("Refresh preview"))
        self.b_prev.clicked.connect(self.refresh_preview)
        row.addWidget(self.b_export)
        row.addWidget(self.b_all)
        row.addWidget(self.b_prev)
        ll.addLayout(row)
        self.msg = Banner("", "ok")
        self.msg.setVisible(False)
        ll.addWidget(self.msg)
        left.setMinimumWidth(340)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(10, 0, 0, 0)
        rl.addWidget(section_label("Preview"))
        self.note = muted_label("")
        rl.addWidget(self.note)
        self.preview = QTextBrowser()
        self.preview.setOpenLinks(False)
        rl.addWidget(self.preview, 1)

        split.addWidget(left)
        split.addWidget(right)
        split.setSizes([420, 700])
        self.body.addWidget(split, 1)

        self.source.currentIndexChanged.connect(lambda _i: self.refresh_preview())
        state.record_loaded.connect(lambda _r: self._sources())
        state.batch_changed.connect(self._sources)
        self._sources()

    # ---------------------------------------------------------------- data
    def _sources(self) -> None:
        keep = self.source.currentData()
        self.source.blockSignals(True)
        self.source.clear()
        if self.state.current_record:
            self.source.addItem(f"Current file: {self.state.current_record.name}", "current")
        if self.state.batch_records:
            self.source.addItem(f"Batch results ({len(self.state.batch_records)} files)", "batch")
        if self.source.count() == 0:
            self.source.addItem("Nothing analysed yet", "none")
        idx = self.source.findData(keep)
        self.source.setCurrentIndex(idx if idx >= 0 else 0)
        self.source.blockSignals(False)
        self.refresh_preview()

    def _records(self) -> list:
        kind = self.source.currentData()
        if kind == "current" and self.state.current_record:
            return [self.state.current_record]
        if kind == "batch":
            return list(self.state.batch_records)
        return []

    def _ctx(self):
        self.state.settings.set("investigator", self.investigator.text().strip())
        return build_context(self.state, notes=self.notes.toPlainText(), case=self.case.text().strip(),
                             investigator=self.investigator.text().strip())

    def refresh_preview(self) -> None:
        recs = self._records()
        if not recs:
            self.preview.setHtml("<p>Analyse a file (Metadata Explorer) or run a batch to preview a report.</p>")
            self.note.setText("")
            return
        shown = recs[:3]
        self.note.setText(f"Preview of the first {len(shown)} of {len(recs)} file(s)." if len(recs) > len(shown)
                          else f"{len(recs)} file(s) in this report.")
        self.preview.setHtml(render_html(shown, self._ctx(), "print"))

    # -------------------------------------------------------------- export
    def _export(self) -> None:
        recs = self._records()
        if not recs:
            QMessageBox.information(self, "Report", "Nothing to export yet.")
            return
        path = export_records(self, self.state, recs, self._ctx(), default_fmt=self.fmt.currentData())
        if path:
            self.msg.show_message(f"Saved: {path}", "ok")

    def _export_all(self) -> None:
        recs = self._records()
        if not recs:
            QMessageBox.information(self, "Report", "Nothing to export yet.")
            return
        folder = QFileDialog.getExistingDirectory(self, "Choose a folder for all report formats", self.state.export_dir())
        if not folder:
            return
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base = safe_filename(Path(recs[0].name).stem) if len(recs) == 1 else "combined"
        ctx = self._ctx()
        written, errors = [], []
        QGuiApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for fmt in FORMATS:
                try:
                    written.append(str(write_report(Path(folder) / f"{base}_report_{stamp}.{fmt}", fmt, recs, ctx)))
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"{fmt.upper()}: {type(exc).__name__}: {exc}")
        finally:
            QGuiApplication.restoreOverrideCursor()
        self.state.settings.set("export_dir", folder)
        text = f"{len(written)} report file(s) written to {folder}"
        if errors:
            text += "\nNot created: " + "; ".join(errors)
        self.msg.show_message(text, "warn" if errors else "ok")
