"""HTML -> PDF using Qt's own text engine (no extra dependencies)."""
from __future__ import annotations


def html_to_pdf(html_text: str, path: str, title: str = "Report") -> None:
    from PySide6.QtCore import QMarginsF
    from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument

    doc = QTextDocument()
    doc.setHtml(html_text)
    writer = QPdfWriter(path)
    writer.setTitle(title)
    writer.setCreator("ExifTool Forensic Studio")
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    writer.setPageMargins(QMarginsF(15, 15, 15, 15), QPageLayout.Unit.Millimeter)
    doc.print_(writer)
