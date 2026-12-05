"""Common page scaffold: title, subtitle, optional file picker, record subscription."""
from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget

from core.models import AnalysisRecord
from ui.widgets import FilePickerBar, Banner


class BasePage(QWidget):
    def __init__(self, state, title: str, subtitle: str = "", with_picker: bool = True, scroll: bool = False):
        super().__init__()
        self.setObjectName("Page")
        self.state = state
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 22, 28, 16)
        outer.setSpacing(12)
        t = QLabel(title)
        t.setObjectName("PageTitle")
        outer.addWidget(t)
        if subtitle:
            s = QLabel(subtitle)
            s.setObjectName("PageSubtitle")
            s.setWordWrap(True)
            outer.addWidget(s)
        self.error_banner = Banner("", "error")
        self.error_banner.setVisible(False)
        outer.addWidget(self.error_banner)
        self.picker: Optional[FilePickerBar] = None
        if with_picker:
            self.picker = FilePickerBar(state)
            outer.addWidget(self.picker)
        if scroll:
            area = QScrollArea()
            area.setWidgetResizable(True)
            area.setFrameShape(QScrollArea.Shape.NoFrame)
            host = QWidget()
            host.setObjectName("PageHost")
            self.body = QVBoxLayout(host)
            self.body.setContentsMargins(0, 0, 6, 0)
            self.body.setSpacing(12)
            area.setWidget(host)
            outer.addWidget(area, 1)
        else:
            self.body = QVBoxLayout()
            self.body.setContentsMargins(0, 0, 0, 0)
            self.body.setSpacing(12)
            outer.addLayout(self.body, 1)
        state.record_loaded.connect(self._on_record)
        state.load_failed.connect(self._on_failed)
        state.loading_started.connect(lambda _p: self.error_banner.setVisible(False))

    # subclasses override
    def show_record(self, rec: AnalysisRecord) -> None:  # pragma: no cover - UI hook
        pass

    def _on_record(self, rec: AnalysisRecord) -> None:
        self.error_banner.setVisible(False)
        self.show_record(rec)

    def _on_failed(self, message: str) -> None:
        self.error_banner.show_message(f"Could not analyse the file: {message}", "error")

    def show_existing(self) -> None:
        if self.state.current_record:
            self.show_record(self.state.current_record)
