"""About ExifTool Forensic Studio: about, shortcuts, help."""
from __future__ import annotations

import html
import platform

from PySide6.QtWidgets import QTabWidget, QTextBrowser, QVBoxLayout, QWidget

from app_info import (
    APP_NAME, APP_TITLE, APP_VERSION, AUTHOR_CREDIT, EXIFTOOL_SITE, FORENSIC_DISCLAIMER, GITHUB_PROFILE_URL,
    LINKEDIN_URL, REPO_URL, TARGET_EXIFTOOL_VERSION,
)
from core.paths import data_dir
from ui.base_page import BasePage
from ui.shortcuts import SHORTCUTS


def _qt_versions() -> str:
    try:
        import PySide6
        from PySide6 import QtCore
        return f"PySide6 {PySide6.__version__} (Qt {QtCore.qVersion()})"
    except Exception:  # noqa: BLE001
        return "PySide6"


class AboutPage(BasePage):
    def __init__(self, state):
        super().__init__(state, "About ExifTool Forensic Studio", "", with_picker=False)
        self.tabs = QTabWidget()
        self.about = QTextBrowser()
        self.about.setOpenExternalLinks(True)
        self.keys = QTextBrowser()
        self.help = QTextBrowser()
        self.help.setOpenExternalLinks(True)
        self.tabs.addTab(self.about, "About")
        self.tabs.addTab(self.keys, "Keyboard shortcuts")
        self.tabs.addTab(self.help, "Help")
        self.body.addWidget(self.tabs, 1)
        self._render()
        state.engine_changed.connect(self._render)

    def show_help(self) -> None:
        self.tabs.setCurrentWidget(self.help)

    def _render(self) -> None:
        st = self.state.engine_status
        engine = (f"ExifTool {html.escape(st.version)} &mdash; {html.escape(st.path)}" if st.ready
                  else "ExifTool engine not available (see Settings)")
        disc = "".join(f"<li>{html.escape(d)}</li>" for d in FORENSIC_DISCLAIMER)
        self.about.setHtml(f"""
        <h2>{html.escape(APP_TITLE)}</h2>
        <p>Version {APP_VERSION} &nbsp;·&nbsp; Windows 10/11 x64 &nbsp;·&nbsp; {html.escape(_qt_versions())} &nbsp;·&nbsp; Python {platform.python_version()}</p>
        <p>A read-only digital-forensics metadata workbench. {html.escape(APP_NAME)} uses your installed ExifTool
        as the metadata engine and adds categorised exploration, GPS and timestamp review, hashing, batch
        processing and report generation.</p>
        <h3>Author</h3>
        <p><b>{html.escape(AUTHOR_CREDIT)}</b><br>
        GitHub: <a href="{GITHUB_PROFILE_URL}">{GITHUB_PROFILE_URL}</a><br>
        Project repository: <a href="{REPO_URL}">{REPO_URL}</a><br>
        LinkedIn: <a href="{LINKEDIN_URL}">{LINKEDIN_URL}</a></p>
        <h3>Metadata engine</h3>
        <p>{engine}<br>Targeted version: ExifTool {TARGET_EXIFTOOL_VERSION}.
        ExifTool is written by Phil Harvey &mdash; <a href="{EXIFTOOL_SITE}">{EXIFTOOL_SITE}</a>.
        ExifTool is a separate program distributed under its own licence; it is run as an external process and is not modified.</p>
        <h3>Local data</h3>
        <p>Settings, history database and logs: {html.escape(str(data_dir()))}</p>
        <h3>Limitations and forensic disclaimer</h3><ol>{disc}</ol>
        """)
        rows = "".join(f"<tr><td><b>{html.escape(k)}</b></td><td>{html.escape(d)}</td></tr>" for k, d, _ in SHORTCUTS)
        self.keys.setHtml(f"<h3>Keyboard shortcuts</h3><table cellpadding='6'>{rows}</table>")
        self.help.setHtml("""
        <h3>Getting started</h3>
        <ol><li>Open <i>Settings</i> and make sure ExifTool is found (status shows the version).</li>
        <li>Press <b>Ctrl+O</b> or drag a file onto the window. The file is hashed (SHA-256), analysed with ExifTool, and hashed again to confirm it was not changed.</li>
        <li>Use the sidebar pages to examine the same file from different angles.</li></ol>
        <h3>Pages</h3>
        <ul>
        <li><b>Metadata Explorer</b> &ndash; every tag, grouped by category; search, filter, copy, export.</li>
        <li><b>Image Forensics / Camera Information</b> &ndash; image properties, camera, lens, exposure, editing indicators.</li>
        <li><b>Video / Audio Metadata</b> &ndash; container, codec, duration, tags, creation dates.</li>
        <li><b>GPS &amp; Location</b> &ndash; embedded coordinates in decimal and DMS, map links (only when coordinates exist).</li>
        <li><b>Timestamp Analysis</b> &ndash; embedded vs file-system times and neutral observations.</li>
        <li><b>Hash &amp; Integrity</b> &ndash; SHA-256 / MD5 / SHA-1, compare two files, verify against a known hash.</li>
        <li><b>Batch Processing</b> &ndash; many files or folders, combined and individual reports.</li>
        <li><b>Report Generator</b> &ndash; TXT, CSV, JSON, HTML and PDF reports with your notes.</li></ul>
        <h3>Good practice</h3>
        <ul><li>Work on verified copies of evidence and record hashes before and after.</li>
        <li>Treat metadata as a claim to corroborate, never as proof.</li>
        <li>Save reports to a folder that is separate from the evidence.</li></ul>
        <h3>Troubleshooting</h3>
        <ul><li><b>ExifTool not found</b>: Settings &rarr; browse to exiftool.exe (keep the exiftool_files folder beside it).</li>
        <li><b>Errors or crashes</b>: Settings &rarr; Error log, or the log folder shown there.</li>
        <li><b>Preview unavailable</b>: some formats (RAW, HEIC) cannot be previewed; metadata still works.</li></ul>
        """)
