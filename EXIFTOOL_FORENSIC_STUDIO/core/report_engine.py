"""Report generation: TXT, CSV, JSON, HTML and PDF.

Reports never claim that metadata proves authenticity and always carry the
forensic disclaimer. Every value is HTML-escaped in HTML/PDF output and
spreadsheet-formula-neutralised in CSV output.
"""
from __future__ import annotations

import csv
import html
import io
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, Sequence

from app_info import APP_NAME, APP_VERSION, FORENSIC_DISCLAIMER
from core.file_handler import human_size, safe_filename
from core.hash_engine import LABELS
from core.metadata_parser import STRUCTURAL_ORDER
from core.models import AnalysisRecord

FORMATS = {"txt": "Text (.txt)", "csv": "CSV (.csv)", "json": "JSON (.json)",
           "html": "HTML (.html)", "pdf": "PDF (.pdf)"}


@dataclass
class ReportContext:
    exiftool_version: str = ""
    case_number: str = ""
    investigator: str = ""
    notes: str = ""
    generated_at: str = ""

    def __post_init__(self):
        if not self.generated_at:
            self.generated_at = datetime.now().astimezone().isoformat(timespec="seconds")


def _grouped(rec: AnalysisRecord):
    cats = rec.result.categories()
    order = [c for c in STRUCTURAL_ORDER if c in cats] + [c for c in cats if c not in STRUCTURAL_ORDER]
    return [(c, cats[c]) for c in order]


# --------------------------------------------------------------------- JSON
def render_json(records: Sequence[AnalysisRecord], ctx: ReportContext) -> str:
    files = []
    for rec in records:
        files.append({
            "file_name": rec.name, "file_path": rec.path, "file_size_bytes": rec.size,
            "hashes": rec.hashes, "integrity_check": rec.integrity_text,
            "extracted_at": rec.extracted_at, "status": rec.status, "message": rec.message,
            "warnings": rec.result.warnings, "errors": rec.result.errors,
            "metadata": {cat: [{"key": e.key, "group": e.group1, "tag": e.name, "value": e.raw}
                               for e in entries] for cat, entries in _grouped(rec)},
        })
    doc = {
        "report": {"application": APP_NAME, "application_version": APP_VERSION,
                   "exiftool_version": ctx.exiftool_version, "generated_at": ctx.generated_at,
                   "case_number": ctx.case_number, "investigator": ctx.investigator,
                   "investigation_notes": ctx.notes, "limitations_and_disclaimer": FORENSIC_DISCLAIMER},
        "files": files,
    }
    return json.dumps(doc, indent=2, ensure_ascii=False, default=str)


# ---------------------------------------------------------------------- CSV
def _csv_safe(value: str) -> str:
    if value and (value[0] in "=+@\t\r" or (value[0] == "-" and not re.fullmatch(r"-\d+(\.\d+)?", value))):
        return "'" + value
    return value


def render_csv(records: Sequence[AnalysisRecord], ctx: ReportContext) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(["File Name", "File Path", "File Size (bytes)", "SHA-256", "Extraction Time", "Status",
                "Category", "Group", "Tag", "Value"])
    for rec in records:
        base = [_csv_safe(rec.name), _csv_safe(rec.path), rec.size, rec.sha256, rec.extracted_at, rec.status]
        rows = 0
        for cat, entries in _grouped(rec):
            for e in entries:
                w.writerow(base + [cat, e.group1, e.name, _csv_safe(e.value)])
                rows += 1
        if rows == 0:
            w.writerow(base + ["", "", "", _csv_safe(rec.message)])
    return buf.getvalue()


# --------------------------------------------------------------------- TEXT
def render_txt(records: Sequence[AnalysisRecord], ctx: ReportContext) -> str:
    L: list[str] = []
    bar = "=" * 78
    L += [bar, f"{APP_NAME.upper()} - FORENSIC METADATA REPORT", bar,
          f"Application      : {APP_NAME} {APP_VERSION}",
          f"ExifTool version : {ctx.exiftool_version or 'unknown'}",
          f"Generated        : {ctx.generated_at}",
          f"Case number      : {ctx.case_number or '-'}",
          f"Investigator     : {ctx.investigator or '-'}",
          f"Files in report  : {len(records)}", ""]
    for i, rec in enumerate(records, 1):
        L += ["-" * 78, f"FILE {i} of {len(records)}", "-" * 78,
              f"File name        : {rec.name}", f"File path        : {rec.path}",
              f"File size        : {human_size(rec.size)} ({rec.size} bytes)"]
        for algo in ("sha256", "md5", "sha1"):
            if algo in rec.hashes:
                L.append(f"{LABELS[algo]:<17}: {rec.hashes[algo]}")
        L += [f"Integrity check  : {rec.integrity_text}", f"Extraction time  : {rec.extracted_at}",
              f"Status           : {rec.status}" + (f" - {rec.message}" if rec.message else "")]
        for w_ in rec.result.warnings:
            L.append(f"ExifTool warning : {w_}")
        for e_ in rec.result.errors:
            L.append(f"ExifTool error   : {e_}")
        L.append("")
        for cat, entries in _grouped(rec):
            L.append(f"[{cat}]  ({len(entries)} tags)")
            for e in entries:
                value = e.value.replace("\r", "").replace("\n", "\n" + " " * 46)
                L.append(f"  {e.label:<44} {value}")
            L.append("")
    L += ["-" * 78, "INVESTIGATION NOTES", "-" * 78, ctx.notes.strip() or "(none)", "",
          "-" * 78, "LIMITATIONS AND FORENSIC DISCLAIMER", "-" * 78]
    L += [f"{n}. {t}" for n, t in enumerate(FORENSIC_DISCLAIMER, 1)]
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------- HTML
def _e(value) -> str:
    return html.escape(str(value), quote=True)


_CSS_DARK = """
body{background:#080D0A;color:#E4F5E8;font-family:'Segoe UI',Arial,sans-serif;margin:0;padding:32px;line-height:1.45}
h1{color:#39FF14;font-size:24px;letter-spacing:1px;margin:0 0 4px}
h2{color:#39FF14;border-bottom:1px solid #24452B;padding-bottom:6px;margin-top:34px}
h3{color:#00FF88;margin:22px 0 6px}
.meta td{padding:3px 14px 3px 0;vertical-align:top}.meta td:first-child{color:#91A99A;white-space:nowrap}
table.t{border-collapse:collapse;width:100%;margin-bottom:8px}
table.t td,table.t th{border:1px solid #24452B;padding:5px 8px;text-align:left;vertical-align:top;word-break:break-word}
table.t th{background:#142219;color:#91A99A}
table.t tr:nth-child(even) td{background:#101A13}
.mono{font-family:Consolas,'Cascadia Mono',monospace}
.warn{color:#FACC15}.err{color:#FF4545}.muted{color:#91A99A}
.box{border:1px solid #24452B;background:#101A13;padding:12px 16px;border-radius:6px}
"""
_CSS_PRINT = """
body{background:#FFFFFF;color:#111111;font-family:'Segoe UI',Arial,sans-serif;font-size:9pt}
h1{color:#0B5D1E;font-size:17pt}h2{color:#0B5D1E;font-size:13pt;margin-top:20pt}h3{color:#157A2E;font-size:10.5pt}
.mono{font-family:Consolas,'Courier New',monospace}.warn{color:#9A6B00}.err{color:#B00020}.muted{color:#555555}
"""


def render_html(records: Sequence[AnalysisRecord], ctx: ReportContext, theme: str = "dark") -> str:
    border = "#24452B" if theme == "dark" else "#999999"
    tattr = '' if theme == "dark" else f' border="1" cellspacing="0" cellpadding="4" style="border-color:{border}"'
    out: list[str] = [
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>",
        f"<title>{_e(APP_NAME)} - Forensic Metadata Report</title>",
        f"<style>{_CSS_DARK if theme == 'dark' else _CSS_PRINT}</style></head><body>",
        f"<h1>{_e(APP_NAME.upper())}</h1><div class='muted'>Forensic metadata report</div><br>",
        "<table class='meta'>",
    ]
    for k, v in [("Application", f"{APP_NAME} {APP_VERSION}"), ("ExifTool version", ctx.exiftool_version or "unknown"),
                 ("Generated", ctx.generated_at), ("Case number", ctx.case_number or "-"),
                 ("Investigator", ctx.investigator or "-"), ("Files in report", len(records))]:
        out.append(f"<tr><td>{_e(k)}</td><td>{_e(v)}</td></tr>")
    out.append("</table>")
    for i, rec in enumerate(records, 1):
        out.append(f"<h2>File {i} of {len(records)}: {_e(rec.name)}</h2><table class='meta'>")
        rows = [("File path", rec.path), ("File size", f"{human_size(rec.size)} ({rec.size} bytes)")]
        for algo in ("sha256", "md5", "sha1"):
            if algo in rec.hashes:
                rows.append((LABELS[algo], rec.hashes[algo]))
        rows += [("Integrity check", rec.integrity_text), ("Extraction time", rec.extracted_at),
                 ("Status", rec.status + (f" - {rec.message}" if rec.message else ""))]
        for k, v in rows:
            cls = " class='mono'" if "SHA" in k or "MD5" in k else ""
            out.append(f"<tr><td>{_e(k)}</td><td{cls}>{_e(v)}</td></tr>")
        out.append("</table>")
        for w_ in rec.result.warnings:
            out.append(f"<p class='warn'>ExifTool warning: {_e(w_)}</p>")
        for e_ in rec.result.errors:
            out.append(f"<p class='err'>ExifTool error: {_e(e_)}</p>")
        for cat, entries in _grouped(rec):
            out.append(f"<h3>{_e(cat)} <span class='muted'>({len(entries)} tags)</span></h3>")
            out.append(f"<table class='t' width='100%'{tattr}><tr><th width='34%'>Tag</th><th>Value</th></tr>")
            for e in entries:
                out.append(f"<tr><td>{_e(e.label)}</td><td>{_e(e.value)}</td></tr>")
            out.append("</table>")
    out.append("<h2>Investigation notes</h2>")
    notes = _e(ctx.notes.strip() or "(none)").replace("\n", "<br>")
    out.append(f"<div class='box'>{notes}</div>")
    out.append("<h2>Limitations and forensic disclaimer</h2><ol>")
    out += [f"<li>{_e(t)}</li>" for t in FORENSIC_DISCLAIMER]
    out.append("</ol></body></html>")
    return "\n".join(out)


# ---------------------------------------------------------------- dispatcher
def render(fmt: str, records: Sequence[AnalysisRecord], ctx: ReportContext) -> str:
    fmt = fmt.lower()
    if fmt == "txt":
        return render_txt(records, ctx)
    if fmt == "csv":
        return render_csv(records, ctx)
    if fmt == "json":
        return render_json(records, ctx)
    if fmt == "html":
        return render_html(records, ctx, "dark")
    raise ValueError(f"Unsupported text format: {fmt}")


def write_report(path, fmt: str, records: Sequence[AnalysisRecord], ctx: ReportContext) -> Path:
    """Write a report to *path*. Refuses to overwrite any of the analysed evidence files."""
    target = Path(path)
    evidence = {str(Path(r.path).resolve()).lower() for r in records}
    if str(target.resolve()).lower() in evidence:
        raise ValueError("Refusing to overwrite an evidence file with a report.")
    target.parent.mkdir(parents=True, exist_ok=True)
    fmt = fmt.lower()
    if fmt == "pdf":
        from core.pdf_export import html_to_pdf
        html_to_pdf(render_html(records, ctx, "print"), str(target), title=f"{APP_NAME} report")
    else:
        enc = "utf-8-sig" if fmt == "csv" else "utf-8"     # BOM so Excel opens UTF-8 CSV correctly
        with open(target, "w", encoding=enc, newline="") as fh:
            fh.write(render(fmt, records, ctx))
    return target


def individual_filename(rec: AnalysisRecord, index: int, fmt: str) -> str:
    return f"{index:04d}_{safe_filename(Path(rec.path).name)}.report.{fmt}"


def write_individual_reports(folder, fmts: Iterable[str], records: Sequence[AnalysisRecord],
                             ctx: ReportContext, progress=None) -> list[Path]:
    out = []
    folder = Path(folder)
    for i, rec in enumerate(records, 1):
        for fmt in fmts:
            out.append(write_report(folder / individual_filename(rec, i, fmt), fmt, [rec], ctx))
        if progress:
            progress(i, len(records))
    return out
