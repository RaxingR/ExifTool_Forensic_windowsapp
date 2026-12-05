"""High-level, Qt-free analysis pipeline (hash -> extract -> verify)."""
from __future__ import annotations

from datetime import datetime
from typing import Callable, Iterable, Optional

from core.exiftool_engine import ExifToolEngine
from core.file_handler import validate_file
from core.hash_engine import hash_file
from core.metadata_parser import derive_status
from core.models import AnalysisRecord, MetadataResult

Progress = Callable[[int, int, str], None]


def analyse_file(engine: ExifToolEngine, path, algorithms: Iterable[str] = ("sha256",),
                 verify_after: bool = False, progress: Optional[Progress] = None,
                 cancelled: Optional[Callable[[], bool]] = None) -> AnalysisRecord:
    """Read-only analysis. SHA-256 is taken before extraction and (optionally) again afterwards."""
    p = validate_file(path)
    size = p.stat().st_size
    algos = list(algorithms)
    hashes: dict[str, str] = {}
    if algos:
        if progress:
            progress(0, size, "Calculating hashes")
        hashes = hash_file(p, algos, progress=(lambda d, t: progress(d, t, "Calculating hashes")) if progress else None,
                           cancelled=cancelled)
    if progress:
        progress(0, 0, "Running ExifTool")
    result = engine.extract(p)
    status, message = derive_status(result)
    rec = AnalysisRecord(path=str(p), size=size, hashes=hashes,
                         extracted_at=result.extracted_at or datetime.now().astimezone().isoformat(timespec="seconds"),
                         result=result, status=status, message=message)
    if verify_after and "sha256" in hashes:
        if progress:
            progress(0, size, "Verifying integrity")
        after = hash_file(p, ["sha256"], progress=(lambda d, t: progress(d, t, "Verifying integrity")) if progress else None,
                          cancelled=cancelled)["sha256"]
        rec.hash_after = after
        rec.integrity = "unchanged" if after == hashes["sha256"] else "changed"
    return rec


def failed_record(path, message: str) -> AnalysisRecord:
    """Record for a file that could not be analysed (kept so batches report every input)."""
    import os
    try:
        size = os.path.getsize(path)
    except OSError:
        size = 0
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    res = MetadataResult(path=str(path), extracted_at=now, errors=[message])
    return AnalysisRecord(path=str(path), size=size, hashes={}, extracted_at=now, result=res,
                          status="error", message=message)
