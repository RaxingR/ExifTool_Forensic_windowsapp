"""Filesystem locations (development vs. frozen PyInstaller build)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from app_info import ORG_NAME


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """Directory that contains the executable (frozen) or the project root (dev)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_dir() -> Path:
    """Directory holding bundled read-only resources (assets)."""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", app_dir()))
    return app_dir()


def resource_path(*parts: str) -> Path:
    return resource_dir().joinpath(*parts)


def data_dir() -> Path:
    """Per-user writable data directory (settings, database, logs)."""
    override = os.environ.get("EFS_DATA_DIR")
    if override:
        base = Path(override)
    elif os.name == "nt":
        root = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        base = Path(root) / ORG_NAME
    else:
        base = Path.home() / ".local" / "share" / ORG_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


def logs_dir() -> Path:
    p = data_dir() / "logs"
    p.mkdir(parents=True, exist_ok=True)
    return p


def database_dir() -> Path:
    p = data_dir() / "database"
    p.mkdir(parents=True, exist_ok=True)
    return p
