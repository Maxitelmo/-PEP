import base64
import io
from pathlib import Path
from typing import Optional

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def _set_cell_bg(cell, hex_color: str) -> None:
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def _heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    run = p.add_run(text.upper())
    run.bold = True
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x8B, 0x94, 0x9E)
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)


def render_docx(context: dict, output_path: Path) -> Path:
    doc = Document()

    # ── estilos base ──────────────────────────────────────────────────────────
    style = doc.styles["Normal"]
    style.font.name = "Segoe UI"
    style.font.size = Pt(10)

    # ── encabezado ────────────────────────────────────────────────────────────
    title = doc.add_paragraph()
    run = title.add_run("#PEP — Potencial Elemento Probatorio")
    run.bold = True
    run.font.size = Pt(16)
    run.font.color.rgb = RGBColor(0x58, 0xA6, 0xFF)

    case = context["case"]
    doc.add_paragraph()

    meta = [
        ("Expediente", case.expediente),
        ("Oficina", case.oficina),
        ("Operador", case.operador),
        ("Descripción", case.descripcion),
        ("Timestamp cálculo", case.timestamp_inicio),
        ("Algoritmos", ", ".join(a.upper() for a in case.algoritmos)),
    ]
    for label, value in meta:
        p = doc.add_paragraph()
        p.add_run(f"{label}: ").bold = True
        p.add_run(value)

    # ── resumen ───────────────────────────────────────────────────────────────
    _heading(doc, "Resumen")
    doc.add_paragraph(f"Archivos procesados: {len(context['records'])}")
    doc.add_paragraph(f"Volumen total: {context['total_size']}")

    # ── tabla de hashes ───────────────────────────────────────────────────────
    _heading(doc, "Tabla de hashes")

    algorithms = case.algoritmos
    col_headers = ["#", "Vista previa", "Nombre", "Ruta de origen", "Tamaño"] + [a.upper() for a in algorithms] + ["Custodia"]
    col_widths = [Inches(0.3), Inches(0.9), Inches(1.1), Inches(1.6), Inches(0.5)] + [Inches(1.8)] * len(algorithms) + [Inches(0.8)]

    table = doc.add_table(rows=1, cols=len(col_headers))
    table.style = "Table Grid"

    # encabezado de tabla
    hdr_cells = table.rows[0].cells
    for i, (hdr, width) in enumerate(zip(col_headers, col_widths)):
        hdr_cells[i].text = hdr
        hdr_cells[i].width = width
        _set_cell_bg(hdr_cells[i], "161B22")
        run = hdr_cells[i].paragraphs[0].runs[0]
        run.bold = True
        run.font.color.rgb = RGBColor(0x8B, 0x94, 0x9E)
        run.font.size = Pt(9)

    for idx, row in enumerate(context["rows"]):
        cells = table.add_row().cells

        cells[0].text = str(idx + 1)

        # miniatura o icono
        if row["thumb_b64"]:
            try:
                img_bytes = base64.b64decode(row["thumb_b64"])
                cells[1].paragraphs[0].add_run().add_picture(
                    io.BytesIO(img_bytes), width=Inches(0.9)
                )
            except Exception:
                cells[1].text = row["icon"]
        else:
            p = cells[1].paragraphs[0]
            run = p.add_run(row["icon"])
            run.font.size = Pt(20)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        cells[2].text = row["name"]
        cells[3].text = row["origin_path"]
        cells[3].paragraphs[0].runs[0].font.size = Pt(8)
        cells[4].text = row["human_size"]

        for i, alg in enumerate(algorithms):
            cell = cells[5 + i]
            cell.text = row["hashes"].get(alg, "—")
            run = cell.paragraphs[0].runs[0]
            run.font.name = "Courier New"
            run.font.size = Pt(8)
            run.font.color.rgb = RGBColor(0x3F, 0xB9, 0x50)

        # columna custodia
        v_cell = cells[5 + len(algorithms)]
        v = row.get("verify_ok")
        if v is None:
            v_cell.text = "—"
        elif v:
            v_cell.text = "✔ ÍNTEGRO"
            v_cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(0x3F, 0xB9, 0x50)
            v_cell.paragraphs[0].runs[0].bold = True
        else:
            v_cell.text = "✘ ERROR"
            v_cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(0xF7, 0x81, 0x66)
            v_cell.paragraphs[0].runs[0].bold = True

        if idx % 2 == 1:
            for c in cells:
                _set_cell_bg(c, "161B22")

    # ── pie ───────────────────────────────────────────────────────────────────
    doc.add_paragraph()
    footer_p = doc.add_paragraph()
    footer_run = footer_p.add_run(f"#PEP — Hash de Potencial Elemento Probatorio  |  Generado: {case.timestamp_inicio}")
    footer_run.font.size = Pt(8)
    footer_run.font.color.rgb = RGBColor(0x8B, 0x94, 0x9E)

    doc.save(str(output_path))
    return output_path
