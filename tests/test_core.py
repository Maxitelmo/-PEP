import hashlib
import tempfile
from pathlib import Path

import pytest

from pep.core.hasher import hash_file
from pep.core.scanner import scan_and_hash, total_bytes, human_size
from pep.core.custody import copy_to_custody, verify_custody, write_report_checksums
from pep.core.case import CaseInfo


# ── hasher ────────────────────────────────────────────────────────────────────

def test_hash_file_known_value(tmp_path):
    f = tmp_path / "test.txt"
    f.write_bytes(b"cadena de prueba forense")
    result = hash_file(f, ["sha256", "md5"])
    expected_sha256 = hashlib.sha256(b"cadena de prueba forense").hexdigest()
    expected_md5 = hashlib.md5(b"cadena de prueba forense").hexdigest()
    assert result["sha256"] == expected_sha256
    assert result["md5"] == expected_md5


def test_hash_file_progress_callback(tmp_path):
    f = tmp_path / "big.bin"
    f.write_bytes(b"x" * 200_000)
    calls = []
    hash_file(f, ["sha256"], progress_callback=lambda p, t: calls.append((p, t)))
    assert len(calls) >= 3
    assert calls[-1][0] == calls[-1][1]  # último: procesado == total


def test_hash_empty_file(tmp_path):
    f = tmp_path / "empty.bin"
    f.write_bytes(b"")
    result = hash_file(f, ["sha256"])
    assert result["sha256"] == hashlib.sha256(b"").hexdigest()


# ── scanner ───────────────────────────────────────────────────────────────────

def test_scan_single_file(tmp_path):
    f = tmp_path / "doc.txt"
    f.write_bytes(b"evidencia")
    records = scan_and_hash(f, ["sha256", "md5"])
    assert len(records) == 1
    assert records[0].size_bytes == len(b"evidencia")
    assert records[0].origin_path == str(f.resolve())
    assert "sha256" in records[0].hashes
    assert "md5" in records[0].hashes


def test_scan_directory(tmp_path):
    (tmp_path / "a.txt").write_bytes(b"aaa")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.txt").write_bytes(b"bbb")
    records = scan_and_hash(tmp_path, ["sha256"])
    assert len(records) == 2


def test_scan_callbacks(tmp_path):
    f = tmp_path / "x.bin"
    f.write_bytes(b"data")
    started, done = [], []
    scan_and_hash(f, ["sha256"], on_file_start=started.append, on_file_done=done.append)
    assert len(started) == 1
    assert len(done) == 1


def test_total_bytes_and_human_size(tmp_path):
    (tmp_path / "f1.bin").write_bytes(b"a" * 1024)
    (tmp_path / "f2.bin").write_bytes(b"b" * 1024)
    records = scan_and_hash(tmp_path, ["sha256"])
    assert total_bytes(records) == 2048
    assert human_size(2048) == "2.00 KB"


def test_human_size_zero():
    assert human_size(0) == "0.00 B"


def test_human_size_large_values():
    assert human_size(1024 ** 2) == "1.00 MB"
    assert human_size(1024 ** 3) == "1.00 GB"


# ── custody ───────────────────────────────────────────────────────────────────

def test_copy_and_verify(tmp_path):
    src = tmp_path / "source"
    src.mkdir()
    (src / "archivo.txt").write_bytes(b"dato forense")
    records = scan_and_hash(src, ["sha256", "md5"])

    custody = tmp_path / "custodia"
    copy_to_custody(records, custody)

    results = verify_custody(records, custody)
    assert all(r["ok"] for r in results)


def test_custody_detects_tampering(tmp_path):
    src = tmp_path / "source"
    src.mkdir()
    (src / "archivo.txt").write_bytes(b"dato original")
    records = scan_and_hash(src, ["sha256"])

    custody = tmp_path / "custodia"
    copy_to_custody(records, custody)
    (custody / "archivo.txt").write_bytes(b"dato alterado")

    results = verify_custody(records, custody)
    assert not results[0]["ok"]


def test_write_report_checksums(tmp_path):
    rpt = tmp_path / "reporte.pdf"
    rpt.write_bytes(b"contenido pdf simulado")
    checksum_path = write_report_checksums(tmp_path, [rpt])
    content = checksum_path.read_text()
    expected = hashlib.sha256(b"contenido pdf simulado").hexdigest()
    assert expected in content
    assert "reporte.pdf" in content


# ── case ──────────────────────────────────────────────────────────────────────

def test_case_folder_name():
    case = CaseInfo(
        expediente="MPF-2026/001",
        oficina="UFI 3",
        operador="Pérez",
        descripcion="Teléfono celular",
    )
    folder = case.folder_name()
    assert folder.startswith("MPF-2026-001_")
    assert len(folder) > 13
