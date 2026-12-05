"""Hash & Integrity page: hashing, two-file comparison, expected-hash verification, hash reports."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (
    QCheckBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton, QVBoxLayout,
)

from core.file_handler import human_size, validate_file, FileError
from core.hash_engine import (
    LABELS, HashCancelled, compare_hashes, hash_file, identify_algorithm, normalize_hash, render_hash_report,
)
from ui import theme
from ui.base_page import BasePage
from ui.widgets import Banner, Card, HashField, KeyValueTable, hand, make_primary, muted_label, section_label


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class HashIntegrityPage(BasePage):
    def __init__(self, state):
        super().__init__(state, "Hash & Evidence Integrity",
                         "SHA-256 (primary) plus optional MD5 / SHA-1 legacy identifiers. Files are read in chunks and never modified.",
                         with_picker=False, scroll=True)
        self._task = None
        self._single: Optional[dict] = None
        self._comparison: Optional[dict] = None
        self._compare_items: list = []

        # ---- options / progress (shared)
        opts = QHBoxLayout()
        self.chk_md5 = QCheckBox("MD5 (legacy)")
        self.chk_sha1 = QCheckBox("SHA-1 (legacy)")
        self.chk_md5.setChecked(True)
        self.chk_sha1.setChecked(True)
        opts.addWidget(muted_label("SHA-256 is always calculated.", wrap=False))
        opts.addWidget(self.chk_md5)
        opts.addWidget(self.chk_sha1)
        opts.addStretch(1)
        self.body.addLayout(opts)

        # ---- single file
        self.body.addWidget(section_label("1. Calculate hashes for a file"))
        card = Card()
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 12)
        row = QHBoxLayout()
        self.path1 = QLineEdit()
        self.path1.setPlaceholderText("File to hash…")
        b = hand(QPushButton("Browse…"))
        b.clicked.connect(lambda: self._browse(self.path1))
        self.b_use = hand(QPushButton("Use current file"))
        self.b_use.clicked.connect(self._use_current)
        self.b_calc = make_primary(QPushButton("Calculate"))
        self.b_calc.clicked.connect(self._calculate)
        for w in (self.path1, b, self.b_use, self.b_calc):
            row.addWidget(w, 1 if w is self.path1 else 0)
        cl.addLayout(row)
        self.f_sha256 = HashField("SHA-256")
        self.f_md5 = HashField("MD5 (legacy)")
        self.f_sha1 = HashField("SHA-1 (legacy)")
        for f in (self.f_sha256, self.f_md5, self.f_sha1):
            cl.addWidget(f)
        self.info1 = muted_label("")
        cl.addWidget(self.info1)
        self.body.addWidget(card)

        # ---- progress
        prow = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.b_cancel = hand(QPushButton("Cancel"))
        self.b_cancel.setVisible(False)
        self.b_cancel.clicked.connect(self._cancel)
        prow.addWidget(self.progress, 1)
        prow.addWidget(self.b_cancel)
        self.body.addLayout(prow)

        # ---- verify against expected hash
        self.body.addWidget(section_label("2. Verify against an expected hash"))
        card2 = Card()
        c2 = QHBoxLayout(card2)
        c2.setContentsMargins(14, 12, 14, 12)
        self.expected = QLineEdit()
        self.expected.setPlaceholderText("Paste a known SHA-256 / SHA-1 / MD5 (algorithm detected from length)…")
        self.b_verify = hand(QPushButton("Verify"))
        self.b_verify.clicked.connect(self._verify)
        c2.addWidget(self.expected, 1)
        c2.addWidget(self.b_verify)
        self.body.addWidget(card2)
        self.verify_banner = Banner("", "info")
        self.verify_banner.setVisible(False)
        self.body.addWidget(self.verify_banner)

        # ---- compare
        self.body.addWidget(section_label("3. Compare two files"))
        card3 = Card()
        c3 = QVBoxLayout(card3)
        c3.setContentsMargins(14, 12, 14, 12)
        self.path_a, self.path_b = QLineEdit(), QLineEdit()
        for label, edit in (("File A", self.path_a), ("File B", self.path_b)):
            r = QHBoxLayout()
            lab = QLabel(label)
            lab.setFixedWidth(50)
            edit.setPlaceholderText(f"{label}…")
            bb = hand(QPushButton("Browse…"))
            bb.clicked.connect(lambda _=False, e=edit: self._browse(e))
            r.addWidget(lab)
            r.addWidget(edit, 1)
            r.addWidget(bb)
            c3.addLayout(r)
        r = QHBoxLayout()
        self.b_compare = make_primary(QPushButton("Compare"))
        self.b_compare.clicked.connect(self._compare)
        r.addWidget(self.b_compare)
        r.addStretch(1)
        c3.addLayout(r)
        self.verdict = QLabel("")
        self.verdict.setObjectName("Verdict")
        c3.addWidget(self.verdict)
        self.t_cmp = KeyValueTable(["Algorithm", "File A", "File B", "Result"]).fit_to_contents()
        self.t_cmp.setColumnWidth(0, 130)
        self.t_cmp.setColumnWidth(1, 400)
        self.t_cmp.setColumnWidth(2, 400)
        c3.addWidget(self.t_cmp)
        self.body.addWidget(card3)

        # ---- export
        row = QHBoxLayout()
        self.b_export = make_primary(QPushButton("Export hash report…"))
        self.b_export.clicked.connect(self._export)
        self.b_export.setEnabled(False)
        row.addWidget(self.b_export)
        row.addStretch(1)
        self.body.addLayout(row)
        self.body.addStretch(1)
        self.t_cmp.set_rows([("SHA-256", None, None, None)])

    # ------------------------------------------------------------------ helpers
    def _algos(self) -> list[str]:
        a = ["sha256"]
        if self.chk_md5.isChecked():
            a.append("md5")
        if self.chk_sha1.isChecked():
            a.append("sha1")
        return a

    def _browse(self, edit: QLineEdit) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select file", self.state.start_dir(), "All files (*.*)")
        if path:
            edit.setText(path)
            self.state.remember_dir(path)

    def _use_current(self) -> None:
        if self.state.current_record:
            self.path1.setText(self.state.current_record.path)
        else:
            self.state.message.emit("No file analysed yet.")

    def _busy(self, on: bool) -> None:
        for w in (self.b_calc, self.b_compare, self.b_verify, self.b_use):
            w.setEnabled(not on)
        self.progress.setVisible(on)
        self.b_cancel.setVisible(on)
        if on:
            self.progress.setRange(0, 100)
            self.progress.setValue(0)

    def _on_progress(self, done: int, total: int, message: str) -> None:
        if total > 0:
            self.progress.setValue(int(done * 100 / total))
            self.progress.setFormat(f"{message} %p%")

    def _cancel(self) -> None:
        if self._task:
            self._task.cancel()

    def _fail(self, message: str) -> None:
        self._busy(False)
        if message.startswith("HashCancelled"):
            self.state.message.emit("Hashing cancelled.")
        else:
            QMessageBox.warning(self, "Hashing failed", message)

    def _validated(self, edit: QLineEdit) -> Optional[str]:
        try:
            return str(validate_file(edit.text()))
        except FileError as exc:
            QMessageBox.warning(self, "File problem", str(exc))
            return None

    # ------------------------------------------------------------------ single file
    def _calculate(self) -> None:
        path = self._validated(self.path1)
        if not path:
            return
        algos = self._algos()

        def job(progress, cancel, p, a):
            return {"path": p, "size": os.path.getsize(p), "computed_at": _now(),
                    "hashes": hash_file(p, a, progress=lambda d, t: progress(d, t, "Hashing"), cancelled=cancel.is_set)}

        self._busy(True)
        self._task = self.state.tasks.submit(job, path, algos, on_result=self._calc_done, on_error=self._fail,
                                             on_progress=self._on_progress)

    def _calc_done(self, item: dict) -> None:
        self._busy(False)
        self._single = item
        h = item["hashes"]
        self.f_sha256.set_value(h.get("sha256", ""))
        self.f_md5.set_value(h.get("md5", ""))
        self.f_sha1.set_value(h.get("sha1", ""))
        self.info1.setText(f"{item['path']}  ·  {human_size(item['size'])}  ·  computed {item['computed_at']}")
        self.b_export.setEnabled(True)
        self.state.message.emit("Hashes calculated")

    def _verify(self) -> None:
        if not self._single:
            self.verify_banner.show_message("Calculate the file's hashes first (section 1).", "warn")
            return
        expected = normalize_hash(self.expected.text())
        algo = identify_algorithm(expected)
        if not algo:
            self.verify_banner.show_message("The expected value is not a valid MD5 (32), SHA-1 (40) or SHA-256 (64) hex string.", "error")
            return
        have = self._single["hashes"].get(algo)
        if have is None:
            self.verify_banner.show_message(f"{LABELS[algo]} was not calculated for this file. Tick it above and calculate again.", "warn")
        elif have == expected:
            self.verify_banner.show_message(f"MATCH: the file's {LABELS[algo]} equals the expected value.", "ok")
        else:
            self.verify_banner.show_message(f"MISMATCH: the file's {LABELS[algo]} does NOT equal the expected value.", "error")

    # ------------------------------------------------------------------ compare
    def _compare(self) -> None:
        a, b = self._validated(self.path_a), self._validated(self.path_b)
        if not a or not b:
            return
        algos = self._algos()

        def job(progress, cancel, pa, pb, al):
            sa, sb = os.path.getsize(pa), os.path.getsize(pb)
            total = max(sa + sb, 1)
            ha = hash_file(pa, al, progress=lambda d, t: progress(d, total, "Hashing file A"), cancelled=cancel.is_set)
            hb = hash_file(pb, al, progress=lambda d, t: progress(sa + d, total, "Hashing file B"), cancelled=cancel.is_set)
            return [{"path": pa, "size": sa, "hashes": ha, "computed_at": _now()},
                    {"path": pb, "size": sb, "hashes": hb, "computed_at": _now()}]

        self._busy(True)
        self._task = self.state.tasks.submit(job, a, b, algos, on_result=self._compare_done, on_error=self._fail,
                                             on_progress=self._on_progress)

    def _compare_done(self, items: list) -> None:
        self._busy(False)
        ia, ib = items
        results = compare_hashes(ia["hashes"], ib["hashes"])
        same = bool(results) and all(results.values())
        self.verdict.setText("MATCH: files are byte-identical (all calculated hashes agree)" if same
                             else "DIFFERENT: the files are not identical")
        self.verdict.setStyleSheet(f"color: {theme.color('accent') if same else theme.color('error')};")
        rows = [(LABELS[algo], ia["hashes"][algo], ib["hashes"][algo], "MATCH" if results[algo] else "DIFFERENT")
                for algo in results]
        self.t_cmp.set_rows(rows)
        self._comparison = {"a": ia["path"], "b": ib["path"], "results": results}
        self._compare_items = items
        self.b_export.setEnabled(True)

    # ------------------------------------------------------------------ export
    def _export(self) -> None:
        items = list(self._compare_items) if self._compare_items else []
        if self._single and not any(i["path"] == self._single["path"] for i in items):
            items.insert(0, self._single)
        if not items:
            return
        start = os.path.join(self.state.export_dir(), "hash_report_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".txt")
        path, sel = QFileDialog.getSaveFileName(self, "Export hash report", start,
                                                "Text (*.txt);;CSV (*.csv);;JSON (*.json)")
        if not path:
            return
        fmt = "csv" if sel.startswith("CSV") else "json" if sel.startswith("JSON") else "txt"
        if not path.lower().endswith("." + fmt):
            path += "." + fmt
        evidence = {str(Path(i["path"]).resolve()).lower() for i in items}
        if str(Path(path).resolve()).lower() in evidence:
            QMessageBox.warning(self, "Not allowed", "Refusing to overwrite an evidence file with a report.")
            return
        try:
            with open(path, "w", encoding="utf-8-sig" if fmt == "csv" else "utf-8", newline="") as fh:
                fh.write(render_hash_report(items, fmt, self._comparison if self._compare_items else None))
        except OSError as exc:
            QMessageBox.critical(self, "Export failed", str(exc))
            return
        self.state.settings.set("export_dir", os.path.dirname(path))
        self.state.message.emit(f"Hash report saved: {path}")
