"""Timestamp Analysis page."""
from __future__ import annotations

import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from core.models import AnalysisRecord
from core.timestamp_analysis import analyse_timestamps, delta_vs_reference
from ui.base_page import BasePage
from ui.widgets import Banner, Card, KeyValueTable, copy_text, hand, muted_label, section_label


class TimestampAnalysisPage(BasePage):
    def __init__(self, state):
        super().__init__(state, "Timestamp Analysis",
                         "Embedded and file-system timestamps side by side. Differences are observations, not conclusions.",
                         scroll=True)
        self.body.addWidget(Banner(
            "Timestamps found in metadata are claims made by the file. Their presence does not make them authentic, and "
            "file-system times change when files are copied or extracted.", "warn"))
        self.body.addWidget(section_label("Key timestamps"))
        self.t_key = KeyValueTable(["Timestamp", "Value (as stored)", "Timezone", "Source"]).fit_to_contents()
        for i, w in enumerate((250, 260, 100)):
            self.t_key.setColumnWidth(i, w)
        self.body.addWidget(self.t_key)

        head = QHBoxLayout()
        head.addWidget(section_label("Chronological comparison (all date/time tags)"))
        head.addStretch(1)
        self.b_copy = hand(QPushButton("Copy table"))
        self.b_copy.clicked.connect(self._copy_table)
        head.addWidget(self.b_copy)
        self.body.addLayout(head)
        self.ref_label = muted_label("")
        self.body.addWidget(self.ref_label)
        self.t_cmp = KeyValueTable(["Date / time (wall-clock)", "Tag", "Source", "Δ vs reference"])
        self.t_cmp.setMinimumHeight(300)
        for i, w in enumerate((230, 300, 160)):
            self.t_cmp.setColumnWidth(i, w)
        self.body.addWidget(self.t_cmp)

        self.body.addWidget(section_label("Observations"))
        self.card = Card()
        cl = QVBoxLayout(self.card)
        cl.setContentsMargins(14, 12, 14, 12)
        self.obs = QLabel("Open a file to compare its timestamps.")
        self.obs.setWordWrap(True)
        self.obs.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        cl.addWidget(self.obs)
        self.body.addWidget(self.card)
        self.body.addStretch(1)
        self.t_key.set_rows([(label, None, None, None) for label in ("DateTimeOriginal", "CreateDate", "ModifyDate",
                                                                    "FileCreateDate", "FileModifyDate")])
        self.show_existing()

    def show_record(self, rec: AnalysisRecord) -> None:
        rep = analyse_timestamps(rec.result)
        rows = []
        for label, row in rep.key_rows:
            if row is None:
                rows.append((label, None, None, None))
            else:
                rows.append((label, row.raw, row.tz or "none stored", row.kind))
        self.t_key.set_rows(rows)

        parsed = sorted([r for r in rep.rows if r.dt], key=lambda r: (r.wallclock, r.name))
        invalid = [r for r in rep.rows if not r.dt]
        ref = next((r for r in rep.rows if r.dt and f"{r.group}:{r.name}" == rep.reference_label), None)
        self.ref_label.setText(f"Reference for Δ: {rep.reference_label}" if rep.reference_label
                               else "No embedded reference timestamp available.")
        cmp_rows = [(r.iso, f"{r.group}:{r.name}", r.kind, delta_vs_reference(r, ref) or ("reference" if r is ref else ""))
                    for r in parsed]
        cmp_rows += [(r.iso, f"{r.group}:{r.name}", r.kind, "") for r in invalid]
        self.t_cmp.set_rows(cmp_rows if cmp_rows else [("No date/time tags found", None, None, None)])
        self.obs.setText("<br><br>".join("•&nbsp;" + html.escape(o) for o in rep.observations))
        self._copy_cache = cmp_rows

    def _copy_table(self) -> None:
        rows = getattr(self, "_copy_cache", [])
        copy_text("\n".join("\t".join(str(c or "") for c in r) for r in rows))
        self.state.message.emit("Timestamp table copied")
