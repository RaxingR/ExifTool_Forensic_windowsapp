"""Safe, read-only wrapper around the ExifTool executable.

* Never uses ``shell=True`` – commands are argument lists.
* Only a fixed allow-list of *read* options can be passed; any write / delete /
  overwrite option is rejected before a process is started.
* Non-ASCII file paths are handed over through a UTF-8 argument file.
"""
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional

from app_info import DEFAULT_EXIFTOOL_DIR, TARGET_EXIFTOOL_VERSION
from core.file_handler import validate_file
from core.metadata_parser import parse_exiftool_json
from core.models import MetadataResult
from core.paths import app_dir

log = logging.getLogger("efs.engine")

IS_WINDOWS = os.name == "nt"
EXE_NAMES = ["exiftool.exe", "exiftool(-k).exe"] if IS_WINDOWS else ["exiftool"]

EXTRACT_OPTIONS = ["-json", "-G0:1", "-a", "-u", "-s"]

# Options this application is allowed to pass to ExifTool (read-only only).
ALLOWED_OPTIONS = frozenset({"-json", "-G0:1", "-G1", "-a", "-u", "-s", "-n", "-ver"})


class ExifToolError(Exception):
    pass


class ExifToolNotFound(ExifToolError):
    pass


@dataclass
class EngineStatus:
    found: bool = False
    path: str = ""
    version: str = ""
    message: str = ""
    companion_ok: bool = True

    @property
    def ready(self) -> bool:
        return self.found and bool(self.version)

    @property
    def matches_target(self) -> bool:
        return self.version == TARGET_EXIFTOOL_VERSION


class ExifToolEngine:
    def __init__(self, configured_path: str = "", timeout: int = 120):
        self._configured = (configured_path or "").strip().strip('"')
        self.timeout = timeout
        self._exe: Optional[Path] = None
        self.version: str = ""

    # ------------------------------------------------------------ discovery
    def set_configured_path(self, path: str) -> None:
        self._configured = (path or "").strip().strip('"')
        self._exe = None
        self.version = ""

    @staticmethod
    def _resolve(candidate: Path) -> Optional[Path]:
        try:
            if candidate.is_file():
                return candidate
            if candidate.is_dir():
                for name in EXE_NAMES:
                    q = candidate / name
                    if q.is_file():
                        return q
                if IS_WINDOWS:
                    for q in sorted(candidate.glob("exiftool*.exe")):
                        if q.is_file():
                            return q
        except OSError:
            pass
        return None

    def candidates(self) -> list[Path]:
        out: list[Path] = []
        if self._configured:
            out.append(Path(self._configured))
        out.append(app_dir())
        out.append(Path(DEFAULT_EXIFTOOL_DIR))
        env = os.environ.get("EXIFTOOL_PATH")
        if env:
            out.append(Path(env))
        return out

    def locate(self) -> Optional[Path]:
        for c in self.candidates():
            r = self._resolve(c)
            if r:
                return r
        found = shutil.which("exiftool")
        return Path(found) if found else None

    # --------------------------------------------------------------- status
    def check(self) -> EngineStatus:
        configured_note = ""
        if self._configured and not self._resolve(Path(self._configured)):
            configured_note = f"Configured path not found ({self._configured}). "
        exe = self.locate()
        self._exe = exe
        if not exe:
            return EngineStatus(
                found=False,
                message=(configured_note + "exiftool.exe was not found. Set its location in "
                         "Settings, or place exiftool.exe and the exiftool_files folder next to "
                         "the application."),
            )
        try:
            proc = self._popen_run([str(exe), "-ver"], timeout=20)
        except ExifToolError as exc:
            return EngineStatus(found=True, path=str(exe), message=configured_note + str(exc))
        version = proc.stdout.decode("utf-8", "replace").strip().splitlines()[0:1]
        version_text = version[0].strip() if version else ""
        if proc.returncode != 0 or not version_text:
            err = proc.stderr.decode("utf-8", "replace").strip()
            return EngineStatus(found=True, path=str(exe),
                                message=configured_note + (err or "ExifTool did not report a version."))
        self.version = version_text
        companion_ok = True
        msg = configured_note
        if IS_WINDOWS and exe.name.lower().startswith("exiftool") and not (exe.parent / "exiftool_files").is_dir():
            companion_ok = False
            msg += ("The exiftool_files folder was not found next to exiftool.exe; keep it in the "
                    "same directory. ")
        if version_text != TARGET_EXIFTOOL_VERSION:
            msg += f"Running ExifTool {version_text} (application targets {TARGET_EXIFTOOL_VERSION})."
        return EngineStatus(True, str(exe), version_text, msg.strip(), companion_ok)

    # ------------------------------------------------------------ execution
    @staticmethod
    def _popen_run(cmd: list[str], timeout: Optional[int], cwd: Optional[str] = None):
        kwargs: dict = {}
        if IS_WINDOWS:
            kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = 0  # SW_HIDE
            kwargs["startupinfo"] = si
        try:
            return subprocess.run(
                cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=timeout, shell=False, cwd=cwd, **kwargs,
            )
        except subprocess.TimeoutExpired as exc:
            raise ExifToolError(f"ExifTool timed out after {timeout} seconds.") from exc
        except FileNotFoundError as exc:
            raise ExifToolNotFound(f"ExifTool executable could not be started: {exc}") from exc
        except OSError as exc:
            raise ExifToolError(f"ExifTool could not be started: {exc}") from exc

    def _run(self, options: Iterable[str], paths: Iterable = ()) -> subprocess.CompletedProcess:
        exe = self._exe or self.locate()
        if not exe:
            raise ExifToolNotFound("ExifTool was not found. Configure its location in Settings.")
        self._exe = exe
        opts = list(options)
        for o in opts:
            if o not in ALLOWED_OPTIONS:
                raise ExifToolError(f"Blocked ExifTool option (read-only mode): {o!r}")
        safe_paths = [str(validate_file(p)) for p in paths]
        cmd = [str(exe), *opts]
        argfile = None
        try:
            if any(not s.isascii() for s in safe_paths):
                fd, argfile = tempfile.mkstemp(prefix="efs_args_", suffix=".txt")
                with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write("\n".join(safe_paths) + "\n")
                cmd += ["-charset", "utf8", "-charset", "filename=utf8", "-@", argfile]
            else:
                cmd += safe_paths
            log.info("ExifTool run: %d option(s), %d file(s)", len(opts), len(safe_paths))
            return self._popen_run(cmd, timeout=self.timeout, cwd=str(exe.parent))
        finally:
            if argfile:
                try:
                    os.unlink(argfile)
                except OSError:
                    pass

    # --------------------------------------------------------------- public
    def extract(self, path) -> MetadataResult:
        """Extract every tag (read-only): exiftool -json -G0:1 -a -u -s <file>."""
        p = validate_file(path)
        proc = self._run(EXTRACT_OPTIONS, [p])
        stdout = proc.stdout.decode("utf-8", "replace").strip()
        stderr = proc.stderr.decode("utf-8", "replace").strip()
        if not stdout:
            raise ExifToolError(stderr or f"ExifTool returned no data (exit code {proc.returncode}).")
        try:
            data = json.loads(stdout)
        except json.JSONDecodeError as exc:
            raise ExifToolError(f"ExifTool returned unreadable output: {exc}. {stderr[:300]}") from exc
        if not isinstance(data, list) or not data or not isinstance(data[0], dict):
            raise ExifToolError("ExifTool returned an unexpected JSON structure.")
        result = parse_exiftool_json(
            str(p), data[0], version=self.version,
            extracted_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        )
        if stderr and stderr not in result.warnings and not result.errors:
            result.warnings.append(stderr.splitlines()[0])
        return result
