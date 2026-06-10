"""
Generación de PDF directamente con ReportLab Platypus.
Ancho exacto por columna en puntos — sin dependencia de CSS.
"""
import base64
import io
import sys
from pathlib import Path
from typing import List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
)
from reportlab.platypus.flowables import HRFlowable
from reportlab.lib.enums import TA_LEFT, TA_CENTER
pt = 1.0  # 1 point = 1 reportlab unit


# ── colores tema claro (legible en papel) ─────────────────────────────────────
C_BRAND   = colors.HexColor("#0969da")
C_DARK    = colors.HexColor("#1f2328")
C_MUTED   = colors.HexColor("#636c76")
C_BG_HDR  = colors.HexColor("#f6f8fa")
C_BG_ALT  = colors.HexColor("#f9fafb")
C_BORDER  = colors.HexColor("#d0d7de")
C_HASH    = colors.HexColor("#1a7f37")
C_OK      = colors.HexColor("#1a7f37")
C_FAIL    = colors.HexColor("#cf222e")
C_WHITE   = colors.white

# ── página landscape A4 ───────────────────────────────────────────────────────
PAGE_SIZE  = landscape(A4)
MARGIN     = 15 * mm
USABLE_W   = PAGE_SIZE[0] - 2 * MARGIN   # ≈ 267 mm ≈ 757 pt

# ── anchos de columna (pt) ───────────────────────────────────────────────────
COL_NUM      = 18
COL_PREVIEW  = 44
COL_NAME     = 90
COL_PATH     = 110
COL_SIZE     = 35
COL_VERIFY   = 52


def _hash_col_widths(n_algs: int) -> List[float]:
    """Reparte el espacio restante entre los algoritmos."""
    fixed = COL_NUM + COL_PREVIEW + COL_NAME + COL_PATH + COL_SIZE + COL_VERIFY
    remaining = USABLE_W - fixed
    return [remaining / n_algs] * n_algs


def _styles():
    base = getSampleStyleSheet()
    normal = ParagraphStyle(
        "pep_normal", parent=base["Normal"],
        fontName="Helvetica", fontSize=8, leading=10, textColor=C_DARK,
    )
    small = ParagraphStyle(
        "pep_small", parent=normal,
        fontName="Helvetica", fontSize=7, leading=9, textColor=C_MUTED,
    )
    mono = ParagraphStyle(
        "pep_mono", parent=normal,
        fontName="Courier", fontSize=7, leading=9, textColor=C_HASH,
    )
    bold = ParagraphStyle(
        "pep_bold", parent=normal,
        fontName="Helvetica-Bold", fontSize=8,
    )
    heading = ParagraphStyle(
        "pep_heading", parent=base["Normal"],
        fontName="Helvetica-Bold", fontSize=9, textColor=C_MUTED,
        spaceAfter=4,
    )
    brand = ParagraphStyle(
        "pep_brand", parent=base["Normal"],
        fontName="Helvetica-Bold", fontSize=16, textColor=C_BRAND,
    )
    return normal, small, mono, bold, heading, brand


def _thumb_image(thumb_b64: str, size: float = 36):
    try:
        data = base64.b64decode(thumb_b64)
        return Image(io.BytesIO(data), width=size, height=size, kind="proportional")
    except Exception:
        return None


def render_pdf(context: dict, output_path: Path) -> Path:
    """Genera el PDF con ReportLab Platypus."""

    case      = context["case"]
    records   = context["records"]
    rows      = context["rows"]
    total_sz  = context["total_size"]
    verify    = context.get("verify_results", [])
    algs      = case.algoritmos

    normal, small, mono, bold, heading, brand = _styles()

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=PAGE_SIZE,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN,  bottomMargin=MARGIN,
    )

    story = []

    # ── encabezado ────────────────────────────────────────────────────────────
    story.append(Paragraph(
        f'#PEP <font color="#636c76" size="11">Potencial Elemento Probatorio</font>',
        brand,
    ))
    story.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER, spaceAfter=6))

    # ── metadatos ─────────────────────────────────────────────────────────────
    meta_data = [
        [Paragraph("<b>Expediente</b>", small),  Paragraph(case.expediente, normal),
         Paragraph("<b>Timestamp</b>", small),   Paragraph(case.timestamp_inicio, normal)],
        [Paragraph("<b>Oficina</b>", small),      Paragraph(case.oficina, normal),
         Paragraph("<b>Operador</b>", small),     Paragraph(case.operador, normal)],
        [Paragraph("<b>Descripción</b>", small),  Paragraph(case.descripcion, normal),
         Paragraph("<b>Algoritmos</b>", small),
         Paragraph(", ".join(a.upper() for a in algs), normal)],
    ]
    meta_table = Table(meta_data, colWidths=[28*mm, 70*mm, 28*mm, None])
    meta_table.setStyle(TableStyle([
        ("VALIGN",    (0,0), (-1,-1), "TOP"),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("TOPPADDING",    (0,0), (-1,-1), 2),
        ("LEFTPADDING",   (0,0), (-1,-1), 0),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 6))

    # ── resumen ───────────────────────────────────────────────────────────────
    story.append(Paragraph("RESUMEN", heading))
    sum_data = [[
        Paragraph(f'<font size="18" color="#0969da"><b>{len(records)}</b></font><br/>'
                  '<font size="8" color="#636c76">Archivos procesados</font>', normal),
        Paragraph(f'<font size="18" color="#0969da"><b>{total_sz}</b></font><br/>'
                  '<font size="8" color="#636c76">Volumen total</font>', normal),
        Paragraph(f'<font size="18" color="#0969da"><b>{len(algs)}</b></font><br/>'
                  '<font size="8" color="#636c76">Algoritmos</font>', normal),
    ]]
    sum_table = Table(sum_data, colWidths=[60*mm, 60*mm, 60*mm])
    sum_table.setStyle(TableStyle([
        ("BOX",       (0,0), (-1,-1), 0.5, C_BORDER),
        ("INNERGRID", (0,0), (-1,-1), 0.5, C_BORDER),
        ("BACKGROUND",(0,0), (-1,-1), C_BG_HDR),
        ("ALIGN",     (0,0), (-1,-1), "CENTER"),
        ("VALIGN",    (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0), (-1,-1), 8),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(sum_table)
    story.append(Spacer(1, 8))

    # ── tabla de hashes ───────────────────────────────────────────────────────
    story.append(Paragraph("TABLA DE HASHES", heading))

    hash_widths = _hash_col_widths(len(algs))
    col_widths  = [COL_NUM, COL_PREVIEW, COL_NAME, COL_PATH, COL_SIZE] + hash_widths + [COL_VERIFY]

    # encabezado
    header_row = [
        Paragraph("#",           bold),
        Paragraph("Vista",       bold),
        Paragraph("Nombre",      bold),
        Paragraph("Ruta origen", bold),
        Paragraph("Tamaño",      bold),
    ] + [Paragraph(a.upper(), bold) for a in algs] + [Paragraph("Custodia", bold)]

    table_data = [header_row]

    for idx, row in enumerate(rows):
        img = None
        if row["thumb_b64"]:
            img = _thumb_image(row["thumb_b64"], size=32)
        preview_cell = img if img else Paragraph(row["icon"], normal)

        hash_cells = [
            Paragraph(row["hashes"].get(alg, "—"), mono)
            for alg in algs
        ]

        # celda de verificación
        v = row.get("verify_ok")
        if v is None:
            verify_cell = Paragraph("—", small)
        elif v:
            verify_cell = Paragraph('<font color="#1a7f37"><b>✔ ÍNTEGRO</b></font>', small)
        else:
            verify_cell = Paragraph('<font color="#cf222e"><b>✘ ERROR</b></font>', small)

        table_data.append([
            Paragraph(str(idx + 1), small),
            preview_cell,
            Paragraph(row["name"], bold),
            Paragraph(row["origin_path"], small),
            Paragraph(row["human_size"], small),
        ] + hash_cells + [verify_cell])

    hash_table = Table(table_data, colWidths=col_widths, repeatRows=1)

    ts = TableStyle([
        ("BACKGROUND",    (0,0), (-1,0),  C_BG_HDR),
        ("TEXTCOLOR",     (0,0), (-1,0),  C_MUTED),
        ("FONTNAME",      (0,0), (-1,0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,0),  8),
        ("BOX",           (0,0), (-1,-1), 0.5, C_BORDER),
        ("INNERGRID",     (0,0), (-1,-1), 0.3, C_BORDER),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
        ("ALIGN",         (0,0), (0,-1),  "CENTER"),
        ("ALIGN",         (1,0), (1,-1),  "CENTER"),
        ("TOPPADDING",    (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("LEFTPADDING",   (0,0), (-1,-1), 4),
        ("RIGHTPADDING",  (0,0), (-1,-1), 4),
    ])
    for i in range(1, len(table_data)):
        if i % 2 == 0:
            ts.add("BACKGROUND", (0,i), (-1,i), C_BG_ALT)

    hash_table.setStyle(ts)
    story.append(hash_table)
    story.append(Spacer(1, 8))

    # ── pie ───────────────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER, spaceBefore=4))
    story.append(Paragraph(
        f"#PEP — Hash de Potencial Elemento Probatorio  |  "
        f"Generado: {case.timestamp_inicio}",
        ParagraphStyle("footer", parent=small, textColor=C_MUTED, fontSize=7),
    ))

    doc.build(story)
    return output_path
