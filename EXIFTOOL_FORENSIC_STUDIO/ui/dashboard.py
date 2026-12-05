"""Dashboard page."""
from __future__ import annotations

import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from app_info import APP_TITLE, APP_VERSION, TARGET_EXIFTOOL_VERSION
from core.file_handler import human_size
from ui.base_page import BasePage
from ui.widgets import Banner, Card, KeyValueTable, StatCard, StatusDot, glow, hand, make_primary, section_label


class DashboardPage(BasePage):
    request_page = Signal(str)

    def __init__(self, state):
        super().__init__(state, "Dashboard", "", with_picker=False, scroll=True)
        # Hero
        hero = Card()
        h = QVBoxLayout(hero)
        h.setContentsMargins(22, 18, 22, 18)
        brand = QLabel(APP_TITLE)
        brand.setObjectName("PageTitle")
        brand.setStyleSheet("font-size: 24pt;")
        glow(brand, "#39FF14", 26, 90)
        sub = QLabel("Read-only metadata investigation workbench powered by ExifTool. "
                     "Original evidence files are never modified.")
        sub.setObjectName("PageSubtitle")
        sub.setWordWrap(True)
        row = QHBoxLayout()
        self.dot = StatusDot()
        self.engine_line = QLabel("")
        self.engine_line.setObjectName("Muted")
        row.addWidget(self.dot)
        row.addWidget(self.engine_line, 1)
        h.addWidget(brand)
        h.addWidget(sub)
        h.addLayout(row)
        self.body.addWidget(hero)

        self.engine_banner = Banner("", "error")
        self.engine_banner.setVisible(False)
        self.body.addWidget(self.engine_banner)

        grid = QGridLayout()
        grid.setSpacing(12)
        self.c_engine = StatCard("ExifTool engine")
        self.c_count = StatCard("Files analysed (this session)")
        self.c_last = StatCard("Last analysed file")
        self.c_integrity = StatCard("SHA-256 integrity status")
        self.c_version = StatCard("Application version")
        for i, c in enumerate((self.c_engine, self.c_count, self.c_last, self.c_integrity, self.c_version)):
            grid.addWidget(c, i // 3, i % 3)
        for col in range(3):
            grid.setColumnStretch(col, 1)
        self.body.addLayout(grid)

        self.body.addWidget(section_label("Quick actions"))
        qa = QHBoxLayout()
        qa.setSpacing(10)
        self.btn_open = make_primary(QPushButton("Open file…"))
        self.btn_open.clicked.connect(self._open_file)
        qa.addWidget(self.btn_open)
        for text, key in [("Analyse folder (Batch)", "batch"), ("Compare / hash files", "hash"),
                          ("Generate report", "report"), ("ExifTool settings", "settings")]:
            b = hand(QPushButton(text))
            b.clicked.connect(lambda _=False, k=key: self.request_page.emit(k))
            qa.addWidget(b)
        qa.addStretch(1)
        self.body.addLayout(qa)

        head = QHBoxLayout()
        head.addWidget(section_label("Recent analysis history"))
        head.addStretch(1)
        self.btn_clear = hand(QPushButton("Clear history"))
        self.btn_clear.setProperty("danger", True)
        self.btn_clear.clicked.connect(self._clear_history)
        head.addWidget(self.btn_clear)
        self.body.addLayout(head)
        self.table = KeyValueTable(["Time", "File", "Type", "Size", "SHA-256", "Status"])
        self.table.setMinimumHeight(260)
        for i, w in enumerate((165, 240, 90, 90, 330, 80)):
            self.table.setColumnWidth(i, w)
        self.table.cellDoubleClicked.connect(self._reanalyse)
        self.table.setToolTip("Double-click a row to analyse that file again.")
        self.body.addWidget(self.table)
        self.body.addStretch(1)
        self._rows: list[dict] = []

        state.engine_changed.connect(self.refresh)
        state.session_count_changed.connect(lambda _n: self.refresh())
        state.record_loaded.connect(lambda _r: self.refresh())
        state.history_changed.connect(self.refresh_history)
        self.refresh()
        self.refresh_history()

    # ------------------------------------------------------------------
    def _open_file(self) -> None:
        from PySide6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(self, "Select evidence file (read-only analysis)",
                                              self.state.start_dir(), "All files (*.*)")
        if path:
            self.state.load_file(path)
            self.request_page.emit("explorer")

    def refresh(self) -> None:
        st = self.state.engine_status
        if st.ready:
            lvl = "ok" if st.companion_ok and st.matches_target else "warn"
            self.c_engine.set("Ready", f"ExifTool {st.version}\n{st.path}", lvl)
            self.dot.set_level(lvl)
            self.engine_line.setText(f"ExifTool {st.version} ready  -  {st.path}")
            self.engine_banner.setVisible(bool(st.message))
            if st.message:
                self.engine_banner.show_message(st.message, "warn")
        else:
            self.c_engine.set("Not available", st.message, "error")
            self.dot.set_level("error")
            self.engine_line.setText("ExifTool engine not available")
            self.engine_banner.show_message(
                (st.message or "ExifTool was not found.") + "  Open Settings to set the path to exiftool.exe "
                f"(this application targets ExifTool {TARGET_EXIFTOOL_VERSION}).", "error")
        self.c_count.set(str(self.state.session_count), "Counts files analysed since the application started")
        rec = self.state.current_record
        if rec:
            self.c_last.set(rec.name, rec.path)
            if rec.integrity == "unchanged":
                self.c_integrity.set("Verified unchanged", f"SHA-256 {rec.sha256[:16]}… identical before and after analysis", "ok")
            elif rec.integrity == "changed":
                self.c_integrity.set("CHANGED", "SHA-256 differs between start and end of analysis. Investigate.", "error")
            elif rec.sha256:
                self.c_integrity.set("Hashed", f"SHA-256 {rec.sha256[:16]}… (post-analysis check disabled)", "warn")
            else:
                self.c_integrity.set("Not computed", "", "warn")
        else:
            self.c_last.set("-", "No file analysed yet")
            self.c_integrity.set("-", "Computed when a file is analysed")
        self.c_version.set(APP_VERSION, f"Engine target: ExifTool {TARGET_EXIFTOOL_VERSION}")

    def refresh_history(self) -> None:
        self._rows = self.state.db.recent(100)
        rows = []
        for r in self._rows:
            rows.append((r["analysed_at"].replace("T", " "), r["name"], r["file_type"] or "-",
                         human_size(r["size"] or 0), r["sha256"] or "-", r["status"] or "-"))
        self.table.set_rows(rows)

    def _reanalyse(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._rows):
            path = self._rows[row]["path"]
            if os.path.isfile(path):
                self.state.load_file(path)
                self.request_page.emit("explorer")
            else:
                self.state.message.emit(f"File no longer exists: {path}")

    def _clear_history(self) -> None:
        from PySide6.QtWidgets import QMessageBox
        if QMessageBox.question(self, "Clear history",
                                "Delete the local analysis history? Evidence files are not affected.") == QMessageBox.StandardButton.Yes:
            self.state.db.clear()
            self.state.settings.clear_recent()
            self.refresh_history()
