"""Reusable widgets shared by the pages."""
from __future__ import annotations

from typing import Iterable, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QImageReader, QKeySequence, QPalette, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QFileDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QMenu, QProgressBar, QPushButton, QSizePolicy, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ui import theme


def repolish(w: QWidget) -> None:
    w.style().unpolish(w)
    w.style().polish(w)
    w.update()


def make_primary(btn: QPushButton) -> QPushButton:
    btn.setProperty("primary", True)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    return btn


def hand(btn: QPushButton) -> QPushButton:
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    return btn


def glow(widget: QWidget, color: str = "#39FF14", blur: int = 22, alpha: int = 110) -> None:
    eff = QGraphicsDropShadowEffect(widget)
    c = QColor(color)
    c.setAlpha(alpha)
    eff.setColor(c)
    eff.setBlurRadius(blur)
    eff.setOffset(0, 0)
    widget.setGraphicsEffect(eff)


def copy_text(text: str) -> None:
    QGuiApplication.clipboard().setText(text or "")


def section_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setObjectName("SectionTitle")
    return lbl


def muted_label(text: str = "", wrap: bool = True) -> QLabel:
    lbl = QLabel(text)
    lbl.setObjectName("Muted")
    lbl.setWordWrap(wrap)
    return lbl


class Banner(QLabel):
    """Coloured notice box: level = info | ok | warn | error."""

    def __init__(self, text: str = "", level: str = "info", parent: Optional[QWidget] = None):
        super().__init__(text, parent)
        self.setWordWrap(True)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.set_level(level)

    def set_level(self, level: str) -> None:
        self.setProperty("banner", level)
        repolish(self)

    def show_message(self, text: str, level: str = "info") -> None:
        self.setText(text)
        self.set_level(level)
        self.setVisible(bool(text))


class Card(QFrame):
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setProperty("card", True)


class StatCard(Card):
    def __init__(self, title: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(2)
        self.title = QLabel(title.upper())
        self.title.setObjectName("StatTitle")
        self.value = QLabel("-")
        self.value.setObjectName("StatValue")
        self.value.setWordWrap(True)
        self.value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.detail = QLabel("")
        self.detail.setObjectName("Muted")
        self.detail.setWordWrap(True)
        lay.addWidget(self.title)
        lay.addWidget(self.value)
        lay.addWidget(self.detail)
        lay.addStretch(1)

    def set(self, value: str, detail: str = "", level: str = "") -> None:
        self.value.setText(value)
        self.value.setProperty("level", level)
        repolish(self.value)
        self.detail.setText(detail)
        self.detail.setVisible(bool(detail))
        self.setToolTip(detail or value)


class StatusDot(QFrame):
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("StatusDot")
        self.setFixedSize(10, 10)

    def set_level(self, level: str) -> None:
        self.setProperty("level", level)
        repolish(self)


class KeyValueTable(QTableWidget):
    """Two-column read-only table. Missing values are shown as 'not present', never invented."""

    def __init__(self, headers: Iterable[str] = ("Field", "Value"), parent: Optional[QWidget] = None):
        headers = list(headers)
        super().__init__(0, len(headers), parent)
        self.setHorizontalHeaderLabels(headers)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(30)
        hh = self.horizontalHeader()
        hh.setStretchLastSection(True)
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.setColumnWidth(0, 270)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._menu)
        self._fit = False

    def set_rows(self, rows: list, muted_text: str = "not present in metadata") -> None:
        """rows: list of tuples; None in a cell means 'not present'."""
        self.setRowCount(len(rows))
        placeholder = self.palette().color(QPalette.ColorRole.PlaceholderText)
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                item = QTableWidgetItem(val if val is not None else muted_text)
                if val is None:
                    item.setForeground(placeholder)
                    f = item.font()
                    f.setItalic(True)
                    item.setFont(f)
                else:
                    item.setToolTip(str(val)[:2000])
                self.setItem(r, c, item)
        if self._fit:
            self._apply_fit()

    def set_items(self, items: list, muted_text: str = "not present in metadata") -> None:
        self.set_rows([tuple(i) for i in items], muted_text)

    def fit_to_contents(self) -> "KeyValueTable":
        self._fit = True
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._apply_fit()
        return self

    def _apply_fit(self) -> None:
        h = self.horizontalHeader().height() + 2
        h += sum(self.rowHeight(r) for r in range(self.rowCount()))
        self.setFixedHeight(max(h, 60))

    def selected_text(self) -> str:
        rows = sorted({i.row() for i in self.selectedItems()})
        lines = []
        for r in rows:
            cells = [self.item(r, c).text() if self.item(r, c) else "" for c in range(self.columnCount())]
            lines.append("\t".join(cells))
        return "\n".join(lines)

    def keyPressEvent(self, event):  # Ctrl+C copies selected rows
        if event.matches(QKeySequence.StandardKey.Copy):
            copy_text(self.selected_text())
            return
        super().keyPressEvent(event)

    def _menu(self, pos) -> None:
        item = self.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        a_val = menu.addAction("Copy value")
        a_row = menu.addAction("Copy row")
        chosen = menu.exec(self.viewport().mapToGlobal(pos))
        if chosen == a_val:
            copy_text(self.item(item.row(), self.columnCount() - 1).text())
        elif chosen == a_row:
            copy_text(self.selected_text() or "\t".join(self.item(item.row(), c).text() for c in range(self.columnCount())))


class ImagePreview(QLabel):
    """Read-only image preview (scaled, auto-rotated). Shows a note for unsupported formats."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(260, 220)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setWordWrap(True)
        self.setProperty("card", True)
        self._pix: Optional[QPixmap] = None
        self.clear_preview()

    def clear_preview(self, text: str = "No preview") -> None:
        self._pix = None
        self.setPixmap(QPixmap())
        self.setText(text)

    def set_path(self, path: Optional[str]) -> None:
        if not path:
            self.clear_preview()
            return
        reader = QImageReader(str(path))
        reader.setAutoTransform(True)
        size = reader.size()
        if size.isValid() and (size.width() > 1600 or size.height() > 1600):
            size.scale(1600, 1600, Qt.AspectRatioMode.KeepAspectRatio)
            reader.setScaledSize(size)
        img = reader.read()
        if img.isNull():
            self.clear_preview("Preview not available for this file type\n(metadata is still fully extracted)")
            return
        self._pix = QPixmap.fromImage(img)
        self._refresh()

    def _refresh(self) -> None:
        if self._pix and not self._pix.isNull():
            self.setText("")
            self.setPixmap(self._pix.scaled(max(self.width() - 12, 1), max(self.height() - 12, 1),
                                            Qt.AspectRatioMode.KeepAspectRatio,
                                            Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refresh()


class HashField(QWidget):
    """Label + read-only monospace value + copy button."""

    def __init__(self, label: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self.label = QLabel(label)
        self.label.setFixedWidth(110)
        self.label.setObjectName("Muted")
        self.edit = QLineEdit()
        self.edit.setReadOnly(True)
        self.edit.setFont(theme.mono_font(10))
        self.edit.setPlaceholderText("-")
        self.btn = hand(QPushButton("Copy"))
        self.btn.setFixedWidth(70)
        self.btn.clicked.connect(lambda: copy_text(self.edit.text()))
        lay.addWidget(self.label)
        lay.addWidget(self.edit, 1)
        lay.addWidget(self.btn)

    def set_value(self, value: str) -> None:
        self.edit.setText(value or "")
        self.edit.setCursorPosition(0)
        self.btn.setEnabled(bool(value))


class FilePickerBar(Card):
    """Shows the current evidence file and lets the user open another one."""

    def __init__(self, state, parent: Optional[QWidget] = None, hint: Optional[str] = None):
        super().__init__(parent)
        self.state = state
        self._hint = hint or "No file loaded. Click “Open file…” or drag & drop a file anywhere in this window."
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(12)
        self.btn = make_primary(QPushButton("Open file…"))
        self.btn.clicked.connect(self.browse)
        self.label = QLabel(self._hint)
        self.label.setObjectName("Muted")
        self.label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.progress = QProgressBar()
        self.progress.setFixedWidth(220)
        self.progress.setVisible(False)
        lay.addWidget(self.btn)
        lay.addWidget(self.label, 1)
        lay.addWidget(self.progress)
        state.loading_started.connect(self._started)
        state.loading_progress.connect(self._progress)
        state.record_loaded.connect(self._loaded)
        state.load_failed.connect(self._failed)
        if state.current_record:
            self._loaded(state.current_record)

    def browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select evidence file (read-only analysis)",
                                              self.state.start_dir(), "All files (*.*)")
        if path:
            self.state.load_file(path)

    def _started(self, path: str) -> None:
        self.btn.setEnabled(False)
        self.label.setText(path)
        self.label.setToolTip(path)
        self.progress.setRange(0, 0)
        self.progress.setVisible(True)

    def _progress(self, done: int, total: int, message: str) -> None:
        if total > 0:
            self.progress.setRange(0, 100)
            self.progress.setValue(int(done * 100 / total))
            self.progress.setFormat(f"{message} %p%")
        else:
            self.progress.setRange(0, 0)

    def _finish(self) -> None:
        self.btn.setEnabled(True)
        self.progress.setVisible(False)

    def _loaded(self, rec) -> None:
        self._finish()
        self.label.setText(rec.path)
        self.label.setToolTip(rec.path)

    def _failed(self, _message: str) -> None:
        self._finish()
