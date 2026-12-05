"""Timestamp extraction and neutral, non-conclusive comparison."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Optional

from core.models import MetadataResult

_DT_RE = re.compile(
    r"^\s*(\d{4})[:\-](\d{2})[:\-](\d{2})[ T](\d{2}):(\d{2}):(\d{2})(\.\d+)?\s*(Z|[+-]\d{2}:?\d{2})?\s*$")

KEY_TAGS = [
    ("DateTimeOriginal", ["DateTimeOriginal"]),
    ("CreateDate", ["CreateDate"]),
    ("ModifyDate", ["ModifyDate"]),
    ("FileCreateDate", ["FileCreateDate"]),
    ("FileModifyDate", ["FileModifyDate"]),
    ("FileAccessDate", ["FileAccessDate"]),
    ("MetadataDate (XMP)", ["MetadataDate"]),
    ("Media / Track create date", ["MediaCreateDate", "TrackCreateDate"]),
    ("Media / Track modify date", ["MediaModifyDate", "TrackModifyDate"]),
    ("GPS date/time (UTC)", ["GPSDateTime"]),
]


@dataclass
class TimestampRow:
    key: str
    group: str
    name: str
    raw: str
    dt: Optional[datetime]
    tz: str
    kind: str            # "Embedded metadata" | "File system"
    zero: bool = False

    @property
    def wallclock(self) -> Optional[datetime]:
        return self.dt.replace(tzinfo=None) if self.dt else None

    @property
    def iso(self) -> str:
        if self.dt is None:
            return "invalid / zero date" if self.zero else ""
        return self.dt.isoformat(sep=" ", timespec="seconds" if not self.dt.microsecond else "microseconds")


@dataclass
class TimestampReport:
    rows: list = field(default_factory=list)
    key_rows: list = field(default_factory=list)      # [(label, TimestampRow|None)]
    observations: list = field(default_factory=list)
    reference_label: str = ""


def parse_datetime(text: str):
    """Return (datetime|None, tz_text, is_zero_or_invalid)."""
    m = _DT_RE.match(text or "")
    if not m:
        return None, "", False
    y, mo, d, h, mi, s = (int(x) for x in m.groups()[:6])
    frac, tz = m.group(7), m.group(8) or ""
    if y == 0 or mo == 0 or d == 0:
        return None, tz, True
    try:
        micro = int(round(float(frac) * 1_000_000)) if frac else 0
        dt = datetime(y, mo, d, h, mi, s, min(micro, 999_999))
    except ValueError:
        return None, tz, True
    if tz:
        if tz == "Z":
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            sign = -1 if tz[0] == "-" else 1
            digits = tz[1:].replace(":", "")
            off = timedelta(hours=int(digits[:2]), minutes=int(digits[2:4]))
            dt = dt.replace(tzinfo=timezone(sign * off))
    return dt, tz, False


def format_delta(td: timedelta) -> str:
    total = int(td.total_seconds())
    sign = "+" if total >= 0 else "-"
    total = abs(total)
    days, rem = divmod(total, 86400)
    h, rem = divmod(rem, 3600)
    m, s = divmod(rem, 60)
    clock = f"{h}:{m:02d}:{s:02d}"
    return f"{sign}{days} d {clock}" if days else f"{sign}{clock}"


def analyse_timestamps(result: MetadataResult) -> TimestampReport:
    rep = TimestampReport()
    seen = set()
    for e in result.entries:
        n = e.name.lower()
        if not ("date" in n or "time" in n or n.endswith("when")):
            continue
        if not isinstance(e.raw, str) and not isinstance(e.raw, list):
            continue
        values = e.raw if isinstance(e.raw, list) else [e.raw]
        for v in values:
            if not isinstance(v, str):
                continue
            dt, tz, zero = parse_datetime(v)
            if dt is None and not zero:
                continue
            sig = (e.group1, e.name, v)
            if sig in seen:
                continue
            seen.add(sig)
            kind = "File system" if e.group1.lower() == "system" else "Embedded metadata"
            rep.rows.append(TimestampRow(e.key, e.group1, e.name, v, dt, tz, kind, zero))

    by_name: dict[str, TimestampRow] = {}
    for r in rep.rows:
        by_name.setdefault(r.name.lower(), r)
    for label, names in KEY_TAGS:
        row = next((by_name[n.lower()] for n in names if n.lower() in by_name), None)
        rep.key_rows.append((label, row))

    embedded = [r for r in rep.rows if r.kind == "Embedded metadata" and r.dt]
    ref = (by_name.get("datetimeoriginal") or by_name.get("createdate"))
    if ref is None or ref.dt is None:
        ref = min(embedded, key=lambda r: r.wallclock) if embedded else None
    rep.reference_label = f"{ref.group}:{ref.name}" if ref else ""
    rep.observations = _observations(rep, by_name, ref)
    return rep


def delta_vs_reference(row: TimestampRow, ref: Optional[TimestampRow]) -> str:
    if not ref or not ref.dt or not row.dt or row is ref:
        return ""
    return format_delta(row.wallclock - ref.wallclock)


def _observations(rep: TimestampReport, by: dict, ref: Optional[TimestampRow]) -> list[str]:
    obs: list[str] = []
    emb = [r for r in rep.rows if r.kind == "Embedded metadata"]
    if not emb:
        obs.append("No embedded date/time tags were found. Only file-system timestamps (if any) are "
                   "available, and those change whenever a file is copied or extracted.")
    dto, cd, md = by.get("datetimeoriginal"), by.get("createdate"), by.get("modifydate")
    fm, fc = by.get("filemodifydate"), by.get("filecreatedate")

    def ok(r):
        return r is not None and r.dt is not None

    if ok(dto) and ok(cd) and abs((dto.wallclock - cd.wallclock).total_seconds()) > 1:
        obs.append(f"DateTimeOriginal and CreateDate differ by {format_delta(cd.wallclock - dto.wallclock)}. "
                   "This can happen with scanned, converted or software-processed files, but also with some normal devices.")
    if ok(dto) and ok(md) and (md.wallclock - dto.wallclock).total_seconds() > 1:
        obs.append(f"ModifyDate is later than DateTimeOriginal by {format_delta(md.wallclock - dto.wallclock)}. "
                   "Re-saving or editing in software commonly updates ModifyDate; some cameras and phones also do this.")
    if ok(dto) and ok(fm) and fm.wallclock < dto.wallclock:
        obs.append("The file-system modification time is earlier than the embedded capture time. File-system "
                   "times can be altered by copying/extraction tools and embedded times can be wrong or edited; "
                   "this tool cannot tell which is correct.")
    if ok(fc) and ok(fm) and fc.wallclock > fm.wallclock:
        obs.append("FileCreateDate is later than FileModifyDate, which is common after a file has been copied "
                   "or downloaded to the current volume. It is not evidence of tampering by itself.")
    if any(r.zero for r in rep.rows):
        obs.append("One or more timestamps contain zero or invalid date values (e.g. 0000:00:00). Some devices and "
                   "programs write these as placeholders.")
    now = datetime.now()
    future = [r for r in rep.rows if r.dt and r.wallclock > now + timedelta(days=1)]
    if future:
        obs.append("Timestamps in the future were found: " + ", ".join(f"{r.group}:{r.name}" for r in future[:5]) +
                   ". Device clocks can be set incorrectly.")
    naive = [r for r in emb if r.dt and r.dt.tzinfo is None]
    if naive and any(r.kind == "File system" and r.dt and r.dt.tzinfo for r in rep.rows):
        obs.append("Embedded timestamps carry no timezone/offset, so comparisons with file-system times use the "
                   "local wall-clock values without any timezone correction.")
    obs.append("Timestamps found in metadata are claims made by the file. Their presence does not make them authentic.")
    return obs
