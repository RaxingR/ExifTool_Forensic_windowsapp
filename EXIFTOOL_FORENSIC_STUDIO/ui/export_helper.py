"""Shared 'Export…' flow used by several pages."""
from __future__ import annotations

import logging
import os
from datetime import datetime
from typing import Sequence

from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget

from core.file_handler import safe_filename
from core.models import AnalysisRecord
from core.report_engine import FORMATS, ReportContext, write_report

log = logging.getLogger("efs.export")

FILTERS = ";;".join(FORMATS.values())


def fmt_from_filter(selected: str, path: str) -> str:
    for key, label in FORMATS.items():
        if label == selected:
            return key
    ext = os.path.splitext(path)[1].lstrip(".").lower()
    return ext if ext in FORMATS else "txt"


def build_context(state, notes: str = "", case: str = "", investigator: str = "") -> ReportContext:
    return ReportContext(
        exiftool_version=state.engine_status.version or state.engine.version,
        case_number=case, investigator=investigator or (state.settings.get("investigator") or ""), notes=notes,
    )


def export_records(parent: QWidget, state, records: Sequence[AnalysisRecord], ctx: ReportContext,
                   suggested: str = "", default_fmt: str = "html") -> str:
    """Ask for a path and write one report. Returns the written path or ''."""
    if not records:
        QMessageBox.information(parent, "Nothing to export", "Analyse a file first.")
        return ""
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = suggested or (safe_filename(os.path.splitext(records[0].name)[0]) + f"_report_{stamp}"
                         if len(records) == 1 else f"combined_report_{stamp}")
    start = os.path.join(state.export_dir(), base + "." + default_fmt)
    path, selected = QFileDialog.getSaveFileName(parent, "Export report", start, FILTERS, FORMATS[default_fmt])
    if not path:
        return ""
    fmt = fmt_from_filter(selected, path)
    if not path.lower().endswith("." + fmt):
        path += "." + fmt
    try:
        written = write_report(path, fmt, list(records), ctx)
    except Exception as exc:  # noqa: BLE001
        log.exception("Report export failed")
        QMessageBox.critical(parent, "Export failed", f"{type(exc).__name__}: {exc}")
        return ""
    state.settings.set("export_dir", os.path.dirname(str(written)))
    state.message.emit(f"Report saved: {written}")
    return str(written)
