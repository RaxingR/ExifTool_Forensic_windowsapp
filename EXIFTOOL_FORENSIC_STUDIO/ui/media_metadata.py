"""Video Metadata and Audio Metadata pages (one implementation, two instances)."""
from __future__ import annotations

from PySide6.QtWidgets import QLabel

from core.gps_analysis import extract_gps
from core.models import AnalysisRecord, MetadataResult
from core.summaries import audio_information, media_kind, video_information
from ui.base_page import BasePage
from ui.widgets import Banner, KeyValueTable, muted_label, section_label


class MediaMetadataPage(BasePage):
    def __init__(self, state, kind: str):
        assert kind in ("video", "audio")
        self.kind = kind
        title = "Video Metadata" if kind == "video" else "Audio Metadata"
        sub = ("Container, codec, duration, creation dates and embedded device/GPS information for video files."
               if kind == "video" else "Tags (ID3, Vorbis, MP4, RIFF…), codec and technical properties for audio files.")
        super().__init__(state, title, sub, scroll=True)
        self._summary_fn = video_information if kind == "video" else audio_information
        self.kind_banner = Banner("", "warn")
        self.kind_banner.setVisible(False)
        self.body.addWidget(self.kind_banner)
        self.body.addWidget(section_label("Summary"))
        self.t_sum = KeyValueTable().fit_to_contents()
        self.body.addWidget(self.t_sum)
        self.gps_banner = Banner("", "info")
        self.gps_banner.setVisible(False)
        self.body.addWidget(self.gps_banner)
        self.body.addWidget(section_label("All extracted metadata (excluding file-system attributes)"))
        self.count = muted_label("")
        self.body.addWidget(self.count)
        self.t_all = KeyValueTable(["Tag", "Value", "Group"])
        self.t_all.setMinimumHeight(360)
        self.t_all.setColumnWidth(0, 260)
        self.t_all.setColumnWidth(1, 520)
        self.body.addWidget(self.t_all, 1)
        self.t_sum.set_items([(l, None) for l, _ in self._summary_fn(MetadataResult(path=""))])
        self.show_existing()

    def show_record(self, rec: AnalysisRecord) -> None:
        r = rec.result
        found = media_kind(r)
        if found not in (self.kind, "unknown"):
            self.kind_banner.show_message(
                f"The loaded file looks like “{r.mime or found}”, not {self.kind}. This page is intended for {self.kind} files; "
                "fields that do not apply show as not present.", "warn")
        else:
            self.kind_banner.setVisible(False)
        self.t_sum.set_items(self._summary_fn(r))
        g = extract_gps(r)
        if g.present:
            self.gps_banner.show_message(
                f"Embedded location data found ({g.decimal_text or 'unparsed'}). Open GPS & Location Analysis for details; "
                "coordinates are claims stored in the file, not verified locations.", "ok" if g.valid else "warn")
        else:
            self.gps_banner.setVisible(False)
        rows = [(e.name, e.value.replace("\n", " ⏎ "), e.group1) for e in r.entries
                if e.category not in ("File System", "ExifTool")]
        self.count.setText(f"{len(rows)} tags")
        self.t_all.set_rows(rows)
