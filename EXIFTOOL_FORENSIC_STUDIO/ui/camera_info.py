"""Camera Information page."""
from __future__ import annotations

from core.models import AnalysisRecord, MetadataResult
from core.summaries import camera_body, camera_exposure, camera_lens, camera_shooting
from ui.base_page import BasePage
from ui.widgets import Banner, KeyValueTable, muted_label, section_label


class CameraInfoPage(BasePage):
    def __init__(self, state):
        super().__init__(state, "Camera Information",
                         "Device, lens and shooting parameters recorded in the file.", scroll=True)
        self.sections = []
        for title, fn in [("Camera body", camera_body), ("Lens", camera_lens),
                          ("Exposure", camera_exposure), ("Shooting conditions", camera_shooting)]:
            self.body.addWidget(section_label(title))
            t = KeyValueTable().fit_to_contents()
            t.set_items([(l, None) for l, _ in fn(MetadataResult(path=""))])
            self.body.addWidget(t)
            self.sections.append((t, fn))
        self.body.addWidget(section_label("Manufacturer MakerNotes"))
        self.mn_info = muted_label("")
        self.body.addWidget(self.mn_info)
        self.t_mn = KeyValueTable(["Tag", "Value", "Group"])
        self.t_mn.setMinimumHeight(260)
        self.t_mn.setColumnWidth(0, 260)
        self.t_mn.setColumnWidth(1, 460)
        self.body.addWidget(self.t_mn)
        self.body.addWidget(Banner(
            "Serial numbers and device names can help link files to a device, but they are editable metadata. "
            "A match or mismatch is a lead, not proof of origin.", "info"))
        self.body.addStretch(1)
        self.show_existing()

    def show_record(self, rec: AnalysisRecord) -> None:
        for table, fn in self.sections:
            table.set_items(fn(rec.result))
        mn = [(e.name, e.value.replace("\n", " ⏎ "), e.group1) for e in rec.result.entries if e.category == "MakerNotes"]
        self.mn_info.setText(f"{len(mn)} MakerNotes tags" if mn else "No MakerNotes block found in this file.")
        self.t_mn.set_rows(mn)
