from pathlib import Path
from typing import List

from pep.core.case import CaseInfo
from pep.core.custody import copy_to_custody, verify_custody, write_report_checksums
from pep.core.scanner import FileRecord
from pep.reports.context import build_context
from pep.reports.html_report import render_html
from pep.reports.pdf_report import render_pdf
from pep.reports.docx_report import render_docx

VALID_FORMATS = {"html", "pdf", "docx"}


def export(
    case: CaseInfo,
    records: List[FileRecord],
    output_base: Path,
    formats: List[str],
) -> Path:
    """
    Orquesta la copia de custodia, verificación y generación de reportes.
    Devuelve la carpeta de salida creada.
    """
    formats = [f.lower() for f in formats if f.lower() in VALID_FORMATS]
    if not formats:
        raise ValueError("Debe especificarse al menos un formato válido: html, pdf, docx")

    out_dir = output_base / case.folder_name()
    out_dir.mkdir(parents=True, exist_ok=True)

    custody_dir = out_dir / "custodia"
    copy_to_custody(records, custody_dir)
    verify_results = verify_custody(records, custody_dir)

    ctx = build_context(case, records, custody_dir, verify_results)

    generated: List[Path] = []

    if "html" in formats:
        p = render_html(ctx, out_dir / "reporte.html")
        generated.append(p)

    if "pdf" in formats:
        p = render_pdf(ctx, out_dir / "reporte.pdf")
        generated.append(p)

    if "docx" in formats:
        p = render_docx(ctx, out_dir / "reporte.docx")
        generated.append(p)

    write_report_checksums(out_dir, generated)

    return out_dir
