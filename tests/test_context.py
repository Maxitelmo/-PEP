from pathlib import Path

import pytest

from pep.core.case import CaseInfo
from pep.core.scanner import scan_and_hash
from pep.reports.context import build_context, build_rows


@pytest.fixture
def case():
    return CaseInfo(
        expediente="CTX-001",
        oficina="UFI",
        operador="Test",
        descripcion="Fixture",
        algoritmos=["sha256", "md5"],
    )


@pytest.fixture
def records(tmp_path):
    (tmp_path / "a.txt").write_bytes(b"alpha")
    (tmp_path / "b.txt").write_bytes(b"beta")
    return scan_and_hash(tmp_path, ["sha256", "md5"])


# ── build_rows ────────────────────────────────────────────────────────────────

def test_build_rows_basic(records, tmp_path):
    rows = build_rows(records, tmp_path / "custodia")
    assert len(rows) == len(records)
    for row in rows:
        assert "name" in row
        assert "hashes" in row
        assert "sha256" in row["hashes"]
        assert "md5" in row["hashes"]
        assert row["verify_ok"] is None


def test_build_rows_verify_ok(records, tmp_path):
    verify = [{"file": r.relative_path, "ok": True} for r in records]
    rows = build_rows(records, tmp_path / "custodia", verify)
    assert all(row["verify_ok"] is True for row in rows)


def test_build_rows_verify_fail(records, tmp_path):
    verify = [{"file": r.relative_path, "ok": False} for r in records]
    rows = build_rows(records, tmp_path / "custodia", verify)
    assert all(row["verify_ok"] is False for row in rows)


def test_build_rows_partial_verify(records, tmp_path):
    # Only the first file has a verify result.
    verify = [{"file": records[0].relative_path, "ok": True}]
    rows = build_rows(records, tmp_path / "custodia", verify)
    assert rows[0]["verify_ok"] is True
    assert rows[1]["verify_ok"] is None


def test_build_rows_custody_rel_path_uses_forward_slashes(records, tmp_path):
    rows = build_rows(records, tmp_path / "custodia")
    for row in rows:
        assert "\\" not in row["custody_rel_path"]
        assert row["custody_rel_path"].startswith("custodia/")


# ── build_context ─────────────────────────────────────────────────────────────

def test_build_context_keys(case, records, tmp_path):
    ctx = build_context(case, records, tmp_path / "custodia")
    assert set(ctx.keys()) == {"case", "records", "rows", "total_size"}


def test_build_context_total_size(case, records, tmp_path):
    ctx = build_context(case, records, tmp_path / "custodia")
    # "alpha" = 5 bytes, "beta" = 4 bytes → 9 B
    assert ctx["total_size"] == "9.00 B"


def test_build_context_rows_count(case, records, tmp_path):
    ctx = build_context(case, records, tmp_path / "custodia")
    assert len(ctx["rows"]) == len(records)


def test_build_context_passes_verify(case, records, tmp_path):
    verify = [{"file": r.relative_path, "ok": True} for r in records]
    ctx = build_context(case, records, tmp_path / "custodia", verify)
    assert all(row["verify_ok"] is True for row in ctx["rows"])
