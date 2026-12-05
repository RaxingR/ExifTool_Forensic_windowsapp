"""Plain data models shared by the core and the UI."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional

_DUP_SUFFIX = re.compile(r"\s*\(\d+\)$")


@dataclass(frozen=True)
class MetadataEntry:
    key: str            # raw key exactly as returned by ExifTool
    group0: str         # family-0 group (EXIF, XMP, File, ...)
    group1: str         # family-1 group (IFD0, GPS, System, ...)
    name: str           # tag name (with ExifTool's "(n)" duplicate suffix removed)
    value: str          # display string
    raw: Any = None     # original JSON value
    category: str = ""  # structural category used by the UI

    @property
    def label(self) -> str:
        return f"{self.group1}:{self.name}" if self.group1 else self.name


@dataclass
class MetadataResult:
    path: str
    entries: list[MetadataEntry] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    exiftool_version: str = ""
    extracted_at: str = ""
    _index: dict = field(default_factory=dict, repr=False, compare=False)
    _index_len: int = field(default=-1, repr=False, compare=False)

    def _ensure_index(self) -> dict:
        if self._index_len != len(self.entries):
            idx: dict[str, list[MetadataEntry]] = {}
            for e in self.entries:
                idx.setdefault(e.name.lower(), []).append(e)
            self._index = idx
            self._index_len = len(self.entries)
        return self._index

    @property
    def tag_count(self) -> int:
        return len(self.entries)

    def find_all(self, name: str) -> list[MetadataEntry]:
        return list(self._ensure_index().get(name.lower(), []))

    def find(self, *names: str, groups: Optional[tuple] = None) -> Optional[MetadataEntry]:
        idx = self._ensure_index()
        for name in names:
            for e in idx.get(name.lower(), []):
                if e.value == "":
                    continue
                if groups and e.group0 not in groups and e.group1 not in groups:
                    continue
                return e
        return None

    def value(self, *names: str, groups: Optional[tuple] = None, default: str = "") -> str:
        e = self.find(*names, groups=groups)
        return e.value if e else default

    def categories(self) -> dict[str, list[MetadataEntry]]:
        out: dict[str, list[MetadataEntry]] = {}
        for e in self.entries:
            out.setdefault(e.category, []).append(e)
        return out

    @property
    def mime(self) -> str:
        return self.value("MIMEType")

    @staticmethod
    def base_name(name: str) -> str:
        return _DUP_SUFFIX.sub("", name)


@dataclass
class AnalysisRecord:
    path: str
    size: int
    hashes: dict[str, str]
    extracted_at: str
    result: MetadataResult
    hash_after: str = ""
    integrity: str = "not_checked"     # unchanged | changed | not_checked
    status: str = "ok"                 # ok | warning | error
    message: str = ""

    @property
    def sha256(self) -> str:
        return self.hashes.get("sha256", "")

    @property
    def name(self) -> str:
        import os
        return os.path.basename(self.path)

    @property
    def integrity_text(self) -> str:
        if self.integrity == "unchanged":
            return "Unchanged: SHA-256 identical before and after analysis"
        if self.integrity == "changed":
            return "CHANGED: SHA-256 differs between start and end of analysis"
        return "Not checked"
