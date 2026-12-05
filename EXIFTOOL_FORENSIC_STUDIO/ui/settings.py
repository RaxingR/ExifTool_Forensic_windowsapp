"""Settings page."""
from __future__ import annotations

import os

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QLineEdit, QMessageBox, QPlainTextEdit,
    QPushButton, QSpinBox, QVBoxLayout,
)

from app_info import DEFAULT_EXIFTOOL_DIR, TARGET_EXIFTOOL_VERSION
from core.logging_setup import log_path
from core.paths import logs_dir
from ui.base_page import BasePage
from ui.widgets import Banner, hand, make_primary, muted_label


class SettingsPage(BasePage):
    def __init__(self, state):
        super().__init__(state, "Settings", "Engine location, appearance, analysis options, history and logs.",
                         with_picker=False, scroll=True)
        s = state.settings

        # --- engine
        g = QGroupBox("ExifTool engine")
        gl = QVBoxLayout(g)
        row = QHBoxLayout()
        self.exe = QLineEdit(s.get("exiftool_path") or "")
        self.exe.setPlaceholderText(f"Leave empty to auto-detect (e.g. {DEFAULT_EXIFTOOL_DIR})")
        b1 = hand(QPushButton("Browse exiftool.exe…"))
        b1.clicked.connect(self._browse_exe)
        b2 = hand(QPushButton("Browse folder…"))
        b2.clicked.connect(self._browse_exe_dir)
        row.addWidget(self.exe, 1)
        row.addWidget(b1)
        row.addWidget(b2)
        gl.addLayout(row)
        row2 = QHBoxLayout()
        b3 = make_primary(QPushButton("Apply and test engine"))
        b3.clicked.connect(self._test_engine)
        b4 = hand(QPushButton("Auto-detect"))
        b4.clicked.connect(self._autodetect)
        row2.addWidget(b3)
        row2.addWidget(b4)
        row2.addStretch(1)
        gl.addLayout(row2)
        self.engine_banner = Banner("", "info")
        gl.addWidget(self.engine_banner)
        gl.addWidget(muted_label(f"Keep the exiftool_files folder next to exiftool.exe. The application targets ExifTool "
                                 f"{TARGET_EXIFTOOL_VERSION}; other versions usually work but are not validated."))
        self.body.addWidget(g)

        # --- appearance & export
        g2 = QGroupBox("Appearance and output")
        f2 = QFormLayout(g2)
        self.theme = QComboBox()
        self.theme.addItem("Dark green (default)", "dark")
        self.theme.addItem("Light", "light")
        self.theme.setCurrentIndex(0 if s.get("theme") != "light" else 1)
        self.theme.currentIndexChanged.connect(lambda _i: self._apply_theme())
        f2.addRow("Theme", self.theme)
        er = QHBoxLayout()
        self.export_dir = QLineEdit(s.get("export_dir") or "")
        self.export_dir.setPlaceholderText("Default folder for exported reports")
        b5 = hand(QPushButton("Browse…"))
        b5.clicked.connect(self._browse_export)
        er.addWidget(self.export_dir, 1)
        er.addWidget(b5)
        f2.addRow("Export directory", er)
        self.investigator = QLineEdit(s.get("investigator") or "")
        f2.addRow("Default investigator", self.investigator)
        self.body.addWidget(g2)

        # --- analysis
        g3 = QGroupBox("Analysis")
        f3 = QFormLayout(g3)
        self.verify = QCheckBox("Verify integrity: hash the file before and after analysis and compare")
        self.verify.setChecked(bool(s.get("verify_integrity")))
        self.legacy = QCheckBox("Also calculate MD5 and SHA-1 (legacy identifiers) during analysis")
        self.legacy.setChecked(bool(s.get("legacy_hashes_in_analysis")))
        self.timeout = QSpinBox()
        self.timeout.setRange(10, 3600)
        self.timeout.setSuffix(" s")
        self.timeout.setValue(int(s.get("exiftool_timeout") or 120))
        self.max_recent = QSpinBox()
        self.max_recent.setRange(1, 200)
        self.max_recent.setValue(int(s.get("max_recent") or 20))
        f3.addRow(self.verify)
        f3.addRow(self.legacy)
        f3.addRow("ExifTool timeout per file", self.timeout)
        f3.addRow("Recent files to remember", self.max_recent)
        self.body.addWidget(g3)

        # --- save
        row = QHBoxLayout()
        save = make_primary(QPushButton("Save settings"))
        save.clicked.connect(self._save)
        clear_hist = hand(QPushButton("Clear history and recent files"))
        clear_hist.setProperty("danger", True)
        clear_hist.clicked.connect(self._clear_history)
        row.addWidget(save)
        row.addWidget(clear_hist)
        row.addStretch(1)
        self.body.addLayout(row)
        self.saved = Banner("", "ok")
        self.saved.setVisible(False)
        self.body.addWidget(self.saved)

        # --- logs
        g4 = QGroupBox("Error log")
        l4 = QVBoxLayout(g4)
        l4.addWidget(muted_label(f"Log file: {log_path()}"))
        lr = QHBoxLayout()
        b6 = hand(QPushButton("Open log folder"))
        b6.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(logs_dir()))))
        b7 = hand(QPushButton("Refresh"))
        b7.clicked.connect(self._load_log)
        lr.addWidget(b6)
        lr.addWidget(b7)
        lr.addStretch(1)
        l4.addLayout(lr)
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMinimumHeight(160)
        l4.addWidget(self.log_view)
        self.body.addWidget(g4)
        self.body.addStretch(1)
        self._load_log()
        state.engine_changed.connect(self._show_engine)
        state.theme_changed.connect(self._sync_theme)
        self._show_engine()

    # --------------------------------------------------------------- engine
    def _browse_exe(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Locate exiftool.exe", self.state.start_dir(),
                                              "ExifTool (exiftool*.exe exiftool);;All files (*.*)")
        if path:
            self.exe.setText(path)

    def _browse_exe_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Folder containing exiftool.exe", self.state.start_dir())
        if d:
            self.exe.setText(d)

    def _autodetect(self) -> None:
        self.exe.clear()
        self._test_engine()

    def _test_engine(self) -> None:
        self.state.settings.set("exiftool_path", self.exe.text().strip())
        self.state.refresh_engine()

    def _show_engine(self) -> None:
        st = self.state.engine_status
        if st.ready:
            lvl = "ok" if st.companion_ok and st.matches_target else "warn"
            self.engine_banner.show_message(f"ExifTool {st.version} found at {st.path}" + (f"\n{st.message}" if st.message else ""), lvl)
        else:
            self.engine_banner.show_message(st.message or "ExifTool has not been located yet.", "error")

    # ------------------------------------------------------------ appearance
    def _apply_theme(self) -> None:
        name = self.theme.currentData()
        self.state.settings.set("theme", name)
        self.state.theme_changed.emit(name)

    def _sync_theme(self, name: str) -> None:
        self.theme.blockSignals(True)
        self.theme.setCurrentIndex(1 if name == "light" else 0)
        self.theme.blockSignals(False)

    def _browse_export(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Export directory", self.export_dir.text() or self.state.start_dir())
        if d:
            self.export_dir.setText(d)

    # ----------------------------------------------------------------- save
    def _save(self) -> None:
        s = self.state.settings
        s.set("exiftool_path", self.exe.text().strip(), save=False)
        s.set("export_dir", self.export_dir.text().strip(), save=False)
        s.set("investigator", self.investigator.text().strip(), save=False)
        s.set("verify_integrity", self.verify.isChecked(), save=False)
        s.set("legacy_hashes_in_analysis", self.legacy.isChecked(), save=False)
        s.set("exiftool_timeout", self.timeout.value(), save=False)
        s.set("max_recent", self.max_recent.value(), save=False)
        s.save()
        self.state.refresh_engine()
        self.saved.show_message("Settings saved.", "ok")

    def _clear_history(self) -> None:
        if QMessageBox.question(self, "Clear history", "Delete the analysis history and recent-files list?\n"
                                "Evidence files are not affected.") == QMessageBox.StandardButton.Yes:
            self.state.db.clear()
            self.state.settings.clear_recent()
            self.state.history_changed.emit()
            self.saved.show_message("History cleared.", "ok")

    def _load_log(self) -> None:
        try:
            with open(log_path(), "r", encoding="utf-8", errors="replace") as fh:
                lines = fh.readlines()[-60:]
            self.log_view.setPlainText("".join(lines) or "(log is empty)")
        except OSError:
            self.log_view.setPlainText("(no log file yet)")
