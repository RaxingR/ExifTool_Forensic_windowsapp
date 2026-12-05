"""Metadata Explorer: full categorised metadata browser with search, filter, copy, export."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QSplitter, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)

from core.file_handler import human_size
from core.metadata_parser import ALL_CATEGORIES, STRUCTURAL_ORDER, categories_of
from core.models import AnalysisRecord
from ui.base_page import BasePage
from ui.export_helper import build_context, export_records
from ui.widgets import Banner, Card, HashField, ImagePreview, copy_text, hand, make_primary, muted_label, section_label

ENTRY_ROLE = Qt.ItemDataRole.UserRole


class MetadataExplorerPage(BasePage):
    def __init__(self, state):
        super().__init__(state, "Metadata Explorer",
                         "Complete ExifTool extraction (-json -G0:1 -a -u -s), grouped by category. Read-only.")
        self.rec: AnalysisRecord | None = None
        split = QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)

        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 8, 0)
        ll.setSpacing(10)
        self.preview = ImagePreview()
        ll.addWidget(self.preview, 3)
        self.sum_card = Card()
        sc = QVBoxLayout(self.sum_card)
        sc.setContentsMargins(14, 12, 14, 12)
        self.lbl_name = QLabel("-")
        self.lbl_name.setWordWrap(True)
        f = self.lbl_name.font()
        f.setBold(True)
        self.lbl_name.setFont(f)
        self.lbl_info = muted_label("")
        self.sha = HashField("SHA-256")
        self.sha.label.setFixedWidth(70)
        sc.addWidget(self.lbl_name)
        sc.addWidget(self.lbl_info)
        sc.addWidget(self.sha)
        ll.addWidget(self.sum_card)
        self.status_banner = Banner("", "info")
        self.status_banner.setVisible(False)
        ll.addWidget(self.status_banner)
        left.setMinimumWidth(300)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(8, 0, 0, 0)
        rl.setSpacing(8)
        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search tags, values or groups…  (Ctrl+F)")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.populate)
        self.combo = QComboBox()
        self.combo.addItem("All categories")
        self.combo.addItems(ALL_CATEGORIES)
        self.combo.setToolTip("Filter by source category, or by topic (Camera / Image / Software information).")
        self.combo.currentIndexChanged.connect(self.populate)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.combo)
        rl.addLayout(bar)
        self.tree = QTreeWidget()
        self.tree.setColumnCount(3)
        self.tree.setHeaderLabels(["Tag", "Value", "Group"])
        self.tree.setAlternatingRowColors(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setRootIsDecorated(True)
        self.tree.setColumnWidth(0, 260)
        self.tree.setColumnWidth(1, 420)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._menu)
        self.tree.itemDoubleClicked.connect(lambda it, _c: self.copy_value())
        rl.addWidget(self.tree, 1)
        foot = QHBoxLayout()
        self.count_label = muted_label("", wrap=False)
        foot.addWidget(self.count_label, 1)
        for text, fn in [("Copy value", self.copy_value), ("Copy tag: value", self.copy_pair),
                         ("Expand all", lambda: self.tree.expandAll()), ("Collapse all", lambda: self.tree.collapseAll())]:
            b = hand(QPushButton(text))
            b.clicked.connect(fn)
            foot.addWidget(b)
        self.btn_export = make_primary(QPushButton("Export…"))
        self.btn_export.clicked.connect(self.export)
        foot.addWidget(self.btn_export)
        rl.addLayout(foot)

        split.addWidget(left)
        split.addWidget(right)
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        split.setSizes([340, 800])
        self.body.addWidget(split, 1)
        self.show_existing()

    def focus_search(self) -> None:
        self.search.setFocus()
        self.search.selectAll()

    # ------------------------------------------------------------------
    def show_record(self, rec: AnalysisRecord) -> None:
        self.rec = rec
        self.preview.set_path(rec.path)
        self.lbl_name.setText(rec.name)
        r = rec.result
        self.lbl_info.setText(f"{human_size(rec.size)}  ·  {r.value('FileType') or 'unknown type'}  ·  {r.tag_count} tags")
        self.sha.set_value(rec.sha256)
        if rec.status != "ok":
            self.status_banner.show_message(rec.message, "error" if rec.status == "error" else "warn")
        else:
            self.status_banner.setVisible(False)
        self.populate()

    def populate(self) -> None:
        self.tree.clear()
        if not self.rec:
            self.count_label.setText("")
            return
        needle = self.search.text().strip().lower()
        cat = self.combo.currentText()
        total = shown = 0
        groups: dict[str, list] = {}
        for e in self.rec.result.entries:
            total += 1
            if cat != "All categories" and cat not in categories_of(e):
                continue
            if needle and needle not in e.name.lower() and needle not in e.value.lower() and needle not in e.group1.lower() \
                    and needle not in e.group0.lower():
                continue
            groups.setdefault(e.category, []).append(e)
            shown += 1
        order = [c for c in STRUCTURAL_ORDER if c in groups] + [c for c in groups if c not in STRUCTURAL_ORDER]
        bold = QFont()
        bold.setBold(True)
        self.tree.setUpdatesEnabled(False)
        for c in order:
            top = QTreeWidgetItem([f"{c}  ({len(groups[c])})", "", ""])
            top.setFont(0, bold)
            self.tree.addTopLevelItem(top)
            for e in groups[c]:
                shown_value = e.value.replace("\r", "").replace("\n", " ⏎ ")
                it = QTreeWidgetItem([e.name, shown_value, e.group1])
                it.setToolTip(1, e.value[:3000])
                it.setData(0, ENTRY_ROLE, e)
                top.addChild(it)
        self.tree.setUpdatesEnabled(True)
        self.tree.expandAll()
        self.count_label.setText(f"{shown} of {total} tags shown")
        if total and not shown:
            self.count_label.setText("No tags match the current search/filter")

    # ------------------------------------------------------------------
    def _selected_entry(self):
        items = self.tree.selectedItems()
        return items[0].data(0, ENTRY_ROLE) if items else None

    def copy_value(self) -> None:
        e = self._selected_entry()
        if e:
            copy_text(e.value)
            self.state.message.emit(f"Copied value of {e.name}")

    def copy_pair(self) -> None:
        e = self._selected_entry()
        if e:
            copy_text(f"{e.label}: {e.value}")
            self.state.message.emit(f"Copied {e.label}")

    def _menu(self, pos) -> None:
        item = self.tree.itemAt(pos)
        e = item.data(0, ENTRY_ROLE) if item else None
        if not e:
            return
        m = QMenu(self)
        a1, a2, a3, a4 = (m.addAction("Copy value"), m.addAction("Copy tag name"),
                          m.addAction("Copy “Group:Tag: value”"), m.addAction("Copy raw ExifTool key"))
        chosen = m.exec(self.tree.viewport().mapToGlobal(pos))
        text = {a1: e.value, a2: e.name, a3: f"{e.label}: {e.value}", a4: e.key}.get(chosen)
        if text is not None:
            copy_text(text)

    def export(self) -> None:
        if self.rec:
            export_records(self, self.state, [self.rec], build_context(self.state))
        else:
            self.state.message.emit("Open a file first.")
