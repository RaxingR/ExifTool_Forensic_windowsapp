"""Read-only file helpers: validation, folder scanning, classification."""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Callable, Iterable, Optional

IMAGE_EXT = {
    ".jpg", ".jpeg", ".jpe", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".heic", ".heif",
    ".avif", ".jp2", ".psd", ".svg", ".ico", ".cr2", ".cr3", ".crw", ".nef", ".nrw", ".arw",
    ".srf", ".sr2", ".dng", ".orf", ".rw2", ".raf", ".pef", ".srw", ".3fr", ".iiq", ".x3f",
}
VIDEO_EXT = {
    ".mp4", ".m4v", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".webm", ".3gp", ".3g2", ".mts",
    ".m2ts", ".mpg", ".mpeg", ".mxf", ".ts", ".vob", ".ogv",
}
AUDIO_EXT = {
    ".mp3", ".wav", ".flac", ".aac", ".m4a", ".ogg", ".oga", ".opus", ".wma", ".aif", ".aiff",
    ".alac", ".ape", ".mka", ".amr",
}
DOCUMENT_EXT = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".ods", ".rtf", ".epub"}

CATEGORY_FILTERS = ["All files", "Images", "Video", "Audio", "Documents"]


class FileError(Exception):
    """Raised when a path cannot be used as an evidence file."""


def validate_file(path) -> Path:
    if path is None or not str(path).strip():
        raise FileError("No file selected.")
    text = str(path).strip().strip('"')
    try:
        p = Path(os.path.abspath(os.path.expanduser(text)))
    except (OSError, ValueError) as exc:
        raise FileError(f"Invalid path: {exc}") from exc
    if not p.exists():
        raise FileError(f"File not found: {p}")
    if p.is_dir():
        raise FileError(f"This is a folder, not a file: {p}")
    if not p.is_file():
        raise FileError(f"Not a regular file: {p}")
    if not os.access(p, os.R_OK):
        raise FileError(f"No permission to read: {p}")
    return p


def human_size(num: float) -> str:
    n = float(num)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{int(n)} B" if unit == "B" else f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} TB"


def kind_of(path) -> str:
    ext = Path(str(path)).suffix.lower()
    if ext in IMAGE_EXT:
        return "image"
    if ext in VIDEO_EXT:
        return "video"
    if ext in AUDIO_EXT:
        return "audio"
    if ext in DOCUMENT_EXT:
        return "document"
    return "other"


def _matches(path: Path, category: str) -> bool:
    if category in ("", "All files"):
        return True
    wanted = {"Images": "image", "Video": "video", "Audio": "audio", "Documents": "document"}.get(category)
    return kind_of(path) == wanted


def scan_folder(folder, recursive: bool = True, category: str = "All files",
                cancelled: Optional[Callable[[], bool]] = None, limit: int = 100_000) -> list[Path]:
    root = Path(os.path.abspath(str(folder)))
    if not root.is_dir():
        raise FileError(f"Not a folder: {root}")
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        if cancelled and cancelled():
            break
        if not recursive:
            dirnames[:] = []
        for fn in filenames:
            p = Path(dirpath) / fn
            if _matches(p, category):
                found.append(p)
                if len(found) >= limit:
                    return sorted(found, key=lambda x: str(x).lower())
    return sorted(found, key=lambda x: str(x).lower())


def safe_filename(name: str, maxlen: int = 80) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return (cleaned or "file")[:maxlen]


def dedupe(paths: Iterable) -> list[str]:
    seen, out = set(), []
    for p in paths:
        key = os.path.normcase(os.path.abspath(str(p)))
        if key not in seen:
            seen.add(key)
            out.append(str(p))
    return out
