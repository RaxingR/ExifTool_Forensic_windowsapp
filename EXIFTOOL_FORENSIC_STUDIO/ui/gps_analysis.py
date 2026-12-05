"""GPS & Location Analysis page."""
from __future__ import annotations

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QMessageBox, QPushButton, QVBoxLayout

from core.gps_analysis import GPSInfo, extract_gps, to_dms
from core.models import AnalysisRecord
from ui.base_page import BasePage
from ui.widgets import Banner, Card, KeyValueTable, copy_text, hand, make_primary, muted_label, section_label


class GpsAnalysisPage(BasePage):
    def __init__(self, state):
        super().__init__(state, "GPS & Location Analysis",
                         "Coordinates embedded in the file's metadata. Nothing is guessed or inferred.", scroll=True)
        self.info = GPSInfo()
        self.status = Banner("Open a file to inspect GPS metadata.", "info")
        self.body.addWidget(self.status)
        self.body.addWidget(section_label("Embedded coordinates"))
        self.t_coords = KeyValueTable().fit_to_contents()
        self.body.addWidget(self.t_coords)
        row = QHBoxLayout()
        row.setSpacing(10)
        self.b_osm = make_primary(QPushButton("Open in OpenStreetMap"))
        self.b_gmaps = hand(QPushButton("Open in Google Maps"))
        self.b_copy = hand(QPushButton("Copy decimal coordinates"))
        self.b_osm.clicked.connect(lambda: self._open("osm"))
        self.b_gmaps.clicked.connect(lambda: self._open("google"))
        self.b_copy.clicked.connect(lambda: copy_text(self.info.decimal_text))
        for b in (self.b_osm, self.b_gmaps, self.b_copy):
            b.setEnabled(False)
            row.addWidget(b)
        row.addStretch(1)
        self.body.addLayout(row)
        self.body.addWidget(muted_label(
            "Opening a map link sends the coordinates to a third-party website. Map links are only offered when valid "
            "coordinates exist in the file."))
        self.body.addWidget(Banner(
            "Embedded coordinates are not independently verified physical locations. GPS tags can be wrong (device error, "
            "stale fix), edited, copied from another file or fabricated. Corroborate with other evidence before relying on them.",
            "warn"))
        self.body.addWidget(section_label("All GPS-related tags in the file"))
        self.t_all = KeyValueTable(["Tag", "Value", "Group"])
        self.t_all.setMinimumHeight(220)
        self.t_all.setColumnWidth(0, 260)
        self.t_all.setColumnWidth(1, 460)
        self.body.addWidget(self.t_all)
        self.body.addStretch(1)
        self.t_coords.set_items([("Latitude (decimal)", None), ("Longitude (decimal)", None)])
        self.show_existing()

    def show_record(self, rec: AnalysisRecord) -> None:
        g = extract_gps(rec.result)
        self.info = g
        if g.valid:
            self.status.show_message("Embedded GPS coordinates found.", "ok")
        elif g.present:
            self.status.show_message("GPS tags are present, but no usable coordinates could be derived. "
                                     + " ".join(g.notes), "warn")
        else:
            self.status.show_message("No GPS metadata found in this file. No location is available, and none has been inferred.",
                                     "info")
        items = [
            ("Latitude (decimal)", f"{g.latitude:.6f}" if g.latitude is not None else None),
            ("Longitude (decimal)", f"{g.longitude:.6f}" if g.longitude is not None else None),
            ("Latitude (DMS)", to_dms(g.latitude, "lat") if g.latitude is not None else None),
            ("Longitude (DMS)", to_dms(g.longitude, "lon") if g.longitude is not None else None),
            ("Raw latitude / longitude (as stored)", f"{g.raw_latitude}  /  {g.raw_longitude}" if g.raw_latitude else None),
            ("Altitude", f"{g.altitude:.1f} m" + (" (below sea level)" if g.altitude < 0 else "") if g.altitude is not None else None),
            ("Direction / bearing", g.direction or None),
            ("Speed", g.speed or None),
            ("GPS date/time", g.timestamp or None),
            ("Source tags", g.source or None),
        ] + [(label, value) for label, value in g.extras]
        self.t_coords.set_items(items)
        if g.notes and g.valid:
            self.status.show_message("Embedded GPS coordinates found. Note: " + " ".join(g.notes), "warn")
        for b in (self.b_osm, self.b_gmaps, self.b_copy):
            b.setEnabled(g.valid)
        gps_rows = [(e.name, e.value, e.group1) for e in rec.result.entries if e.category == "GPS"]
        self.t_all.set_rows(gps_rows if gps_rows else [("(no GPS tags)", None, None)])

    def _open(self, which: str) -> None:
        url = self.info.osm_url if which == "osm" else self.info.google_url
        if not url:
            return
        ok = QMessageBox.question(self, "Open external map",
                                  "This opens your web browser and sends the coordinates to a third-party map service.\n\nContinue?")
        if ok == QMessageBox.StandardButton.Yes:
            QDesktopServices.openUrl(QUrl(url))
