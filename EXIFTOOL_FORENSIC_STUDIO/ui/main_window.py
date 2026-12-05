"""Main window: sidebar navigation, stacked pages, shortcuts, drag & drop, status bar."""
from __future__ import annotations

import logging
import os

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QFileDialog, QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget,
)

from app_info import APP_NAME, APP_VERSION, AUTHOR_ALIAS
from ui import theme
from ui.about import AboutPage
from ui.app_state import AppState
from ui.batch_processing import BatchProcessingPage
from ui.camera_info import CameraInfoPage
from ui.dashboard import DashboardPage
from ui.gps_analysis import GpsAnalysisPage
from ui.hash_integrity import HashIntegrityPage
from ui.image_forensics import ImageForensicsPage
from ui.media_metadata import MediaMetadataPage
from ui.metadata_explorer import MetadataExplorerPage
from ui.report_generator import ReportGeneratorPage
from ui.settings import SettingsPage
from ui.shortcuts import SHORTCUTS
from ui.timestamp_analysis import TimestampAnalysisPage
from ui.widgets import copy_text, glow

log = logging.getLogger("efs.window")

ICON_FONT = "Segoe MDL2 Assets"          # ships with Windows 10 / 11
NAV = [  # key, title, glyph
    ("dashboard", "Dashboard", "\uE80F"),
    ("explorer", "Metadata Explorer", "\uE721"),
    ("image", "Image Forensics", "\uE91B"),
    ("video", "Video Metadata", "\uE714"),
    ("audio", "Audio Metadata", "\uE8D6"),
    ("gps", "GPS & Location Analysis", "\uE81D"),
    ("camera", "Camera Information", "\uE722"),
    ("timestamps", "Timestamp Analysis", "\uE121"),
    ("hash", "Hash & Integrity", "\uE72E"),
    ("batch", "Batch Processing", "\uE8A9"),
    ("report", "Report Generator", "\uE8A5"),
    ("settings", "Settings", "\uE713"),
    ("about", "About ExifTool", "\uE946"),
]
FILE_PAGES = {"explorer", "image", "video", "audio", "gps", "camera", "timestamps"}


def glyph_icon(glyph: str, off: str, on: str) -> QIcon:
    icon = QIcon()
    if ICON_FONT not in QFontDatabase.families():
        return icon
    for color, state in ((off, QIcon.State.Off), (on, QIcon.State.On)):
        pm = QPixmap(40, 40)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        f = QFont(ICON_FONT)
        f.setPixelSize(26)
        p.setFont(f)
        p.setPen(QColor(color))
        p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, glyph)
        p.end()
        icon.addPixmap(pm, QIcon.Mode.Normal, state)
    return icon


class MainWindow(QMainWindow):
    def __init__(self, state: AppState):
        super().__init__()
        self.state = state
        self.setWindowTitle(APP_NAME)
        self.resize(1380, 880)
        self.setMinimumSize(1100, 720)
        self.setAcceptDrops(True)
        self._anim = None

        root = QWidget()
        root.setObjectName("Root")
        row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self._build_sidebar())
        self.stack = QStackedWidget()
        self.stack.setObjectName("PageHost")
        row.addWidget(self.stack, 1)
        self.setCentralWidget(root)

        self.pages = {
            "dashboard": DashboardPage(state), "explorer": MetadataExplorerPage(state),
            "image": ImageForensicsPage(state), "video": MediaMetadataPage(state, "video"),
            "audio": MediaMetadataPage(state, "audio"), "gps": GpsAnalysisPage(state),
            "camera": CameraInfoPage(state), "timestamps": TimestampAnalysisPage(state),
            "hash": HashIntegrityPage(state), "batch": BatchProcessingPage(state),
            "report": ReportGeneratorPage(state), "settings": SettingsPage(state), "about": AboutPage(state),
        }
        self.keys = [k for k, _t, _g in NAV]
        for k in self.keys:
            self.stack.addWidget(self.pages[k])
        self.pages["dashboard"].request_page.connect(self.go)

        self._build_status_bar()
        self._bind_shortcuts()
        state.message.connect(lambda t: self.statusBar().showMessage(t, 9000))
        state.load_failed.connect(lambda t: self.statusBar().showMessage("Analysis failed: " + t[:200], 12000))
        state.engine_changed.connect(self._update_engine_label)
        state.theme_changed.connect(self.apply_theme)
        self._refresh_icons()
        self.go("dashboard", animate=False)

    # ------------------------------------------------------------ sidebar
    def _build_sidebar(self) -> QFrame:
        side = QFrame()
        side.setObjectName("Sidebar")
        side.setFixedWidth(252)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        head = QWidget()
        hl = QVBoxLayout(head)
        hl.setContentsMargins(20, 22, 16, 14)
        hl.setSpacing(0)
        t1, t2, sub = QLabel("EXIFTOOL"), QLabel("FORENSIC STUDIO"), QLabel("Metadata forensics workbench")
        for lbl in (t1, t2):
            lbl.setObjectName("Brand")
        sub.setObjectName("BrandSub")
        glow(t1, "#39FF14", 20, 100)
        hl.addWidget(t1)
        hl.addWidget(t2)
        hl.addSpacing(4)
        hl.addWidget(sub)
        lay.addWidget(head)

        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setStyleSheet("QScrollArea{background:transparent;border:none;} "
                           "QScrollArea > QWidget > QWidget{background:transparent;}")
        host = QWidget()
        nl = QVBoxLayout(host)
        nl.setContentsMargins(0, 4, 0, 4)
        nl.setSpacing(1)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.nav_buttons: dict[str, QPushButton] = {}
        for key, title, _glyph in NAV:
            b = QPushButton("  " + title)
            b.setObjectName("NavButton")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setIconSize(QSize(20, 20))
            b.clicked.connect(lambda _=False, k=key: self.go(k))
            self.group.addButton(b)
            self.nav_buttons[key] = b
            nl.addWidget(b)
        nl.addStretch(1)
        area.setWidget(host)
        lay.addWidget(area, 1)

        foot = QWidget()
        fl = QVBoxLayout(foot)
        fl.setContentsMargins(16, 8, 16, 14)
        fl.setSpacing(6)
        self.theme_btn = QPushButton("Switch to light theme")
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_btn.clicked.connect(self.toggle_theme)
        ver = QLabel(f"v{APP_VERSION}  ·  {AUTHOR_ALIAS}")
        ver.setObjectName("BrandSub")
        fl.addWidget(self.theme_btn)
        fl.addWidget(ver)
        lay.addWidget(foot)
        return side

    def _refresh_icons(self) -> None:
        for key, _title, glyph in NAV:
            self.nav_buttons[key].setIcon(glyph_icon(glyph, theme.color("muted"), theme.color("accent")))
        self.theme_btn.setText("Switch to light theme" if theme.mode() == "dark" else "Switch to dark theme")

    # ----------------------------------------------------------- status bar
    def _build_status_bar(self) -> None:
        sb = self.statusBar()
        self.engine_lbl = QLabel("")
        ro = QLabel("READ-ONLY MODE")
        ro.setToolTip("This application only reads evidence files; it never modifies them.")
        sb.addPermanentWidget(self.engine_lbl)
        sb.addPermanentWidget(ro)
        self._update_engine_label()

    def _update_engine_label(self) -> None:
        st = self.state.engine_status
        self.engine_lbl.setText(f"ExifTool {st.version}  ✓  " if st.ready else "ExifTool: not available  ")

    # ----------------------------------------------------------- navigation
    def current_key(self) -> str:
        return self.keys[self.stack.currentIndex()]

    def go(self, key, animate: bool = True) -> None:
        if isinstance(key, int):
            key = self.keys[key] if 0 <= key < len(self.keys) else self.keys[0]
        if key not in self.pages:
            return
        self.stack.setCurrentWidget(self.pages[key])
        self.nav_buttons[key].setChecked(True)
        if animate:
            self._fade_in(self.pages[key])

    def _fade_in(self, page: QWidget) -> None:
        try:
            eff = QGraphicsOpacityEffect(page)
            page.setGraphicsEffect(eff)
            anim = QPropertyAnimation(eff, b"opacity", page)
            anim.setDuration(170)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.finished.connect(lambda p=page: p.setGraphicsEffect(None))
            self._anim = anim
            anim.start()
        except Exception:  # noqa: BLE001 - cosmetic only
            log.exception("fade animation failed")

    # ---------------------------------------------------------- shortcuts
    def _bind_shortcuts(self) -> None:
        actions = {
            "open_file": self.open_file, "open_folder": self.open_folder, "reanalyse": self.reanalyse,
            "search": self.focus_search, "export": lambda: self.go("report"), "copy_sha": self.copy_sha,
            "theme": self.toggle_theme, "settings": lambda: self.go("settings"), "help": self.show_help,
            "quit": self.close,
        }
        self._shortcuts = []
        for seq, _desc, action in SHORTCUTS:
            if action and action in actions:
                self._add_shortcut(seq, actions[action])
        for i in range(9):
            self._add_shortcut(f"Ctrl+{i + 1}", lambda i=i: self.go(i))
        for i in range(4):
            self._add_shortcut(f"Alt+{i + 1}", lambda i=i: self.go(9 + i))

    def _add_shortcut(self, seq: str, fn) -> None:
        sc = QShortcut(QKeySequence(seq), self)
        sc.activated.connect(fn)
        self._shortcuts.append(sc)

    def open_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select evidence file (read-only analysis)",
                                              self.state.start_dir(), "All files (*.*)")
        if path:
            self.state.load_file(path)
            if self.current_key() not in FILE_PAGES:
                self.go("explorer")

    def open_folder(self) -> None:
        self.go("batch")
        self.pages["batch"].add_folder_dialog()

    def reanalyse(self) -> None:
        if self.state.current_record:
            self.state.load_file(self.state.current_record.path)
        else:
            self.statusBar().showMessage("No file to re-analyse yet.", 4000)

    def focus_search(self) -> None:
        self.go("explorer")
        self.pages["explorer"].focus_search()

    def copy_sha(self) -> None:
        rec = self.state.current_record
        if rec and rec.sha256:
            copy_text(rec.sha256)
            self.statusBar().showMessage("SHA-256 copied to clipboard", 4000)
        else:
            self.statusBar().showMessage("No SHA-256 available yet.", 4000)

    def show_help(self) -> None:
        self.go("about")
        self.pages["about"].show_help()

    # --------------------------------------------------------------- theme
    def toggle_theme(self) -> None:
        name = "light" if theme.mode() == "dark" else "dark"
        self.state.settings.set("theme", name)
        self.state.theme_changed.emit(name)

    def apply_theme(self, name: str) -> None:
        theme.apply_theme(QApplication.instance(), name)
        self._refresh_icons()
        for page in self.pages.values():
            page.show_existing() if hasattr(page, "show_existing") else None

    # ------------------------------------------------------- drag and drop
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        if not paths:
            return
        event.acceptProposedAction()
        has_dir = any(os.path.isdir(p) for p in paths)
        if self.current_key() == "batch" or has_dir or len(paths) > 1:
            self.go("batch")
            self.pages["batch"].add_paths(paths)
        else:
            self.state.load_file(paths[0])
            if self.current_key() not in FILE_PAGES:
                self.go("explorer")

    # ------------------------------------------------------------- closing
    def closeEvent(self, event):
        self.state.tasks.cancel_all()
        self.state.tasks.wait_for_done(3000)
        super().closeEvent(event)
