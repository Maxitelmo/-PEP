import hashlib
from pathlib import Path

import pytest
from PIL import Image

from pep.core.case import CaseInfo
from pep.core.scanner import scan_and_hash
from pep.reports.exporter import export


@pytest.fixture
def case():
    return CaseInfo(
        expediente="TEST-2026-001",
        oficina="UFI 3",
        operador="Pérez",
        descripcion="Material de prueba",
        algoritmos=["sha256", "md5"],
    )


@pytest.fixture
def sample_dir(tmp_path):
    """Directorio con un txt, un pdf falso y una imagen."""
    d = tmp_path / "material"
    d.mkdir()
    (d / "nota.txt").write_bytes(b"contenido de texto")
    (d / "informe.pdf").write_bytes(b"%PDF-1.4 fake content")
    img = Image.new("RGB", (200, 150), color=(80, 120, 200))
    img.save(str(d / "foto.jpg"), "JPEG")
    sub = d / "sub"
    sub.mkdir()
    (sub / "extra.txt").write_bytes(b"archivo en subcarpeta")
    return d


def test_export_html(case, sample_dir, tmp_path):
    out = export(case, scan_and_hash(sample_dir, case.algoritmos), tmp_path, ["html"])
    html = out / "reporte.html"
    assert html.exists()
    content = html.read_text(encoding="utf-8")
    assert "TEST-2026-001" in content
    assert "SHA256" in content
    assert "nota.txt" in content
    assert "foto.jpg" in content


def test_export_pdf(case, sample_dir, tmp_path):
    out = export(case, scan_and_hash(sample_dir, case.algoritmos), tmp_path, ["pdf"])
    pdf = out / "reporte.pdf"
    assert pdf.exists()
    assert pdf.stat().st_size > 1024


def test_export_docx(case, sample_dir, tmp_path):
    out = export(case, scan_and_hash(sample_dir, case.algoritmos), tmp_path, ["docx"])
    docx = out / "reporte.docx"
    assert docx.exists()
    assert docx.stat().st_size > 1024


def test_export_all_formats(case, sample_dir, tmp_path):
    records = scan_and_hash(sample_dir, case.algoritmos)
    out = export(case, records, tmp_path, ["html", "pdf", "docx"])
    assert (out / "reporte.html").exists()
    assert (out / "reporte.pdf").exists()
    assert (out / "reporte.docx").exists()


def test_custody_copy_present(case, sample_dir, tmp_path):
    records = scan_and_hash(sample_dir, case.algoritmos)
    out = export(case, records, tmp_path, ["html"])
    assert (out / "custodia" / "nota.txt").exists()
    assert (out / "custodia" / "foto.jpg").exists()
    assert (out / "custodia" / "sub" / "extra.txt").exists()


def test_checksums_file(case, sample_dir, tmp_path):
    records = scan_and_hash(sample_dir, case.algoritmos)
    out = export(case, records, tmp_path, ["html", "pdf"])
    checksum_file = out / "checksums.sha256"
    assert checksum_file.exists()
    content = checksum_file.read_text()
    assert "reporte.html" in content
    assert "reporte.pdf" in content
    # verificar que los hashes son correctos
    for line in content.strip().splitlines():
        expected_hash, fname = line.split(" *")
        actual = hashlib.sha256((out / fname).read_bytes()).hexdigest()
        assert actual == expected_hash


def test_export_invalid_format(case, sample_dir, tmp_path):
    with pytest.raises(ValueError):
        export(case, scan_and_hash(sample_dir, []), tmp_path, ["xyz"])


def test_html_relative_links(case, sample_dir, tmp_path):
    records = scan_and_hash(sample_dir, case.algoritmos)
    out = export(case, records, tmp_path, ["html"])
    content = (out / "reporte.html").read_text(encoding="utf-8")
    assert "custodia/" in content
