import hashlib
import shutil
from pathlib import Path
from typing import List

from pep.core.scanner import FileRecord
from pep.core.hasher import hash_file

CHECKSUM_FILE = "checksums.sha256"


def copy_to_custody(records: List[FileRecord], custody_dir: Path) -> None:
    """Copy each file to custody_dir, preserving the relative directory structure."""
    custody_dir.mkdir(parents=True, exist_ok=True)
    for record in records:
        dest = custody_dir / Path(record.relative_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(record.path, dest)


def verify_custody(records: List[FileRecord], custody_dir: Path) -> List[dict]:
    """
    Re-hash every file in custody_dir and compare against the original digests.

    Returns a list of dicts with keys ``file`` (str, relative path) and
    ``ok`` (bool).
    """
    results = []
    for record in records:
        dest = custody_dir / Path(record.relative_path)
        new_hashes = hash_file(dest, list(record.hashes.keys()))
        match = all(new_hashes[alg] == record.hashes[alg] for alg in record.hashes)
        results.append({"file": record.relative_path, "ok": match})
    return results


def write_report_checksums(output_dir: Path, report_files: List[Path]) -> Path:
    """
    Genera checksums.sha256 con el hash de cada archivo de reporte.
    """
    checksum_path = output_dir / CHECKSUM_FILE
    lines = []
    for rp in report_files:
        if rp.exists():
            hashes = hash_file(rp, ["sha256"])
            lines.append(f"{hashes['sha256']} *{rp.name}")
    checksum_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return checksum_path
