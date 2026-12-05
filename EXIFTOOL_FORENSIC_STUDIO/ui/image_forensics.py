"""Image Forensics page."""
from __future__ import annotations

import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from core.gps_analysis import extract_gps
from core.models import AnalysisRecord, MetadataResult
from core.summaries import capture_and_editing, exposure_information, image_indicators, image_information, media_kind
from ui.base_page import BasePage
from ui.widgets import Banner, Card, ImagePreview, KeyValueTable, section_label


class ImageForensicsPage(BasePage):
    def __init__(self, state):
        super().__init__(state, "Image Forensics",
                         "Image properties, camera settings, capture time and editing indicators taken from embedded metadata.",
                         scroll=True)
        self.kind_banner = Banner("", "warn")
        self.kind_banner.setVisible(False)
        self.body.addWidget(self.kind_banner)

        row = QHBoxLayout()
        row.setSpacing(14)
        self.preview = ImagePreview()
        self.preview.setMinimumHeight(340)
        row.addWidget(self.preview, 4)
        col = QVBoxLayout()
        col.setSpacing(8)
        col.addWidget(section_label("Image information"))
        self.t_image = KeyValueTable().fit_to_contents()
        col.addWidget(self.t_image)
        row.addLayout(col, 5)
        self.body.addLayout(row)

        self.body.addWidget(section_label("Camera and exposure"))
        self.t_exposure = KeyValueTable().fit_to_contents()
        self.body.addWidget(self.t_exposure)
        self.body.addWidget(section_label("Capture time and editing / software information"))
        self.t_capture = KeyValueTable().fit_to_contents()
        self.body.addWidget(self.t_capture)
        self.body.addWidget(section_label("GPS metadata"))
        self.gps_banner = Banner("", "info")
        self.body.addWidget(self.gps_banner)
        self.body.addWidget(section_label("Forensic indicators"))
        self.card = Card()
        cl = QVBoxLayout(self.card)
        cl.setContentsMargins(14, 12, 14, 12)
        self.ind_label = QLabel("")
        self.ind_label.setWordWrap(True)
        self.ind_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        cl.addWidget(self.ind_label)
        self.body.addWidget(self.card)
        self.body.addStretch(1)
        self._empty()
        self.show_existing()

    def _empty(self) -> None:
        for t, items in ((self.t_image, image_information), (self.t_exposure, exposure_information),
                         (self.t_capture, capture_and_editing)):
            t.set_items([(label, None) for label, _ in items(MetadataResult(path=""))])
        self.gps_banner.show_message("Open an image to inspect its GPS metadata.", "info")
        self.ind_label.setText("Open an image to see indicators.")

    def show_record(self, rec: AnalysisRecord) -> None:
        r = rec.result
        self.preview.set_path(rec.path)
        kind = media_kind(r)
        if kind not in ("image", "unknown"):
            self.kind_banner.show_message(f"The loaded file looks like “{r.mime or kind}”, not an image. "
                                          "Fields that do not apply will show as not present.", "warn")
        else:
            self.kind_banner.setVisible(False)
        self.t_image.set_items(image_information(r))
        self.t_exposure.set_items(exposure_information(r))
        self.t_capture.set_items(capture_and_editing(r))
        g = extract_gps(r)
        if g.valid:
            self.gps_banner.show_message(
                f"Embedded GPS coordinates: {g.decimal_text}. See the GPS & Location Analysis page. These are values "
                "stored in the file, not independently verified locations.", "ok")
        elif g.present:
            self.gps_banner.show_message("GPS tags are present but do not form usable coordinates. " + " ".join(g.notes), "warn")
        else:
            self.gps_banner.show_message("No GPS metadata found in this file.", "info")
        self.ind_label.setText("<br>".join("•&nbsp;" + _esc(i) for i in image_indicators(r)))


def _esc(text: str) -> str:
    return html.escape(text)
