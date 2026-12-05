"""GPS extraction and coordinate conversion. Never invents coordinates."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from core.models import MetadataResult

_NUM = re.compile(r"[-+]?\d+(?:\.\d+)?")
_HEMI = {"n": 1, "s": -1, "e": 1, "w": -1, "north": 1, "south": -1, "east": 1, "west": -1}


def parse_coordinate(text, ref: str = "") -> Optional[float]:
    """Parse '22 deg 34' 12.00" N', '22.5700 N', '-88.35' ... into signed decimal degrees."""
    if text is None:
        return None
    s = str(text).strip()
    if not s:
        return None
    cleaned = re.sub(r"deg(rees?)?", " ", s, flags=re.I)
    nums = _NUM.findall(cleaned)
    if not nums:
        return None
    hemi = re.search(r"(?<![A-Za-z])(north|south|east|west|[nsew])(?![A-Za-z])", cleaned, flags=re.I)
    sign = 1.0
    if hemi:
        sign = float(_HEMI[hemi.group(1).lower()])
    elif ref and ref.strip().lower() in _HEMI:
        sign = float(_HEMI[ref.strip().lower()])
    elif nums[0].startswith("-"):
        sign = -1.0
    parts = [abs(float(n)) for n in nums[:3]]
    if len(parts) >= 2:
        if parts[1] >= 60 or (len(parts) == 3 and parts[2] >= 60):
            return None
        value = parts[0] + parts[1] / 60.0 + (parts[2] / 3600.0 if len(parts) == 3 else 0.0)
    else:
        value = parts[0]
    return sign * value


def _parse_altitude(text: str, ref: str = "") -> Optional[float]:
    m = _NUM.search(text or "")
    if not m:
        return None
    v = float(m.group(0))
    below = "below" in (text or "").lower() or "below" in (ref or "").lower() or (ref or "").strip() == "1"
    return -abs(v) if below else v


def to_dms(value: float, axis: str) -> str:
    hemi = ("N" if value >= 0 else "S") if axis == "lat" else ("E" if value >= 0 else "W")
    v = abs(value)
    d = int(v)
    m = int((v - d) * 60)
    s = (v - d - m / 60) * 3600
    return f"{d}° {m}' {s:.2f}\" {hemi}"


@dataclass
class GPSInfo:
    present: bool = False
    valid: bool = False
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altitude: Optional[float] = None
    direction: str = ""
    speed: str = ""
    timestamp: str = ""
    source: str = ""
    raw_latitude: str = ""
    raw_longitude: str = ""
    extras: list = field(default_factory=list)      # [(label, value)]
    notes: list = field(default_factory=list)

    @property
    def decimal_text(self) -> str:
        if self.latitude is None or self.longitude is None:
            return ""
        return f"{self.latitude:.6f}, {self.longitude:.6f}"

    @property
    def osm_url(self) -> str:
        if not self.valid:
            return ""
        lat, lon = f"{self.latitude:.6f}", f"{self.longitude:.6f}"
        return f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}"

    @property
    def google_url(self) -> str:
        return f"https://www.google.com/maps?q={self.latitude:.6f},{self.longitude:.6f}" if self.valid else ""


def extract_gps(result: MetadataResult) -> GPSInfo:
    info = GPSInfo()
    lat_e, lon_e = result.find("GPSLatitude"), result.find("GPSLongitude")
    lat = lon = None
    if lat_e and lon_e:
        lat = parse_coordinate(lat_e.value, result.value("GPSLatitudeRef"))
        lon = parse_coordinate(lon_e.value, result.value("GPSLongitudeRef"))
        info.raw_latitude, info.raw_longitude = lat_e.value, lon_e.value
        info.source = f"{lat_e.label} / {lon_e.label}"
        alt_e = result.find("GPSAltitude")
        if alt_e:
            info.altitude = _parse_altitude(alt_e.value, result.value("GPSAltitudeRef"))
    else:
        pair = result.find("GPSPosition", "GPSCoordinates")
        if pair:
            parts = [p.strip() for p in re.split(r",\s*(?=[-+]?\d)", pair.value)]
            if len(parts) >= 2:
                lat, lon = parse_coordinate(parts[0]), parse_coordinate(parts[1])
                info.raw_latitude, info.raw_longitude = parts[0], parts[1]
                info.source = pair.label
                if len(parts) >= 3:
                    info.altitude = _parse_altitude(parts[2])
    info.present = bool(lat_e or lon_e or result.find("GPSPosition", "GPSCoordinates"))
    if lat is not None and lon is not None:
        info.latitude, info.longitude = lat, lon
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            info.valid = True
            if lat == 0 and lon == 0:
                info.notes.append("Coordinates are exactly 0, 0 (open ocean). This value is often a "
                                  "default or placeholder written by devices/software, not a real location.")
        else:
            info.notes.append("Coordinates are outside the valid latitude/longitude range and were not treated as a location.")
    elif info.present:
        info.notes.append("GPS tags are present but could not be converted to decimal coordinates.")

    d = result.find("GPSImgDirection", "GPSDestBearing")
    if d:
        info.direction = d.value
    sp = result.find("GPSSpeed")
    if sp:
        info.speed = sp.value
    ts = result.find("GPSDateTime")
    if ts:
        info.timestamp = ts.value
    else:
        ds, tm = result.find("GPSDateStamp"), result.find("GPSTimeStamp")
        if ds or tm:
            info.timestamp = " ".join(x.value for x in (ds, tm) if x)
    for label, names in [("Map datum", ("GPSMapDatum",)), ("Processing method", ("GPSProcessingMethod",)),
                         ("Dilution of precision", ("GPSDOP",)), ("Satellites", ("GPSSatellites",)),
                         ("Area information", ("GPSAreaInformation",)), ("Position error", ("GPSHPositioningError",))]:
        e = result.find(*names)
        if e:
            info.extras.append((label, e.value))
    return info
