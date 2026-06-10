from pathlib import Path
from typing import List, Optional

from pep.core.case import CaseInfo
from pep.core.scanner import FileRecord, human_size, total_bytes
from pep.utils.thumbnailer import get_icon, make_thumbnail_b64, mime_to_ext


def build_rows(
    records: List[FileRecord],
    custody_dir: Path,
    verify_results: Optional[list] = None,
) -> list:
    """
    Build the template row list from a list of FileRecords.

    Each row is a plain dict consumed by Jinja2 templates and report
    generators.  ``verify_ok`` is ``True``/``False`` when custody
    verification data is available, or ``None`` when it is not.
    """
    verify_map: dict = {str(v["file"]): v["ok"] for v in (verify_results or [])}

    rows = []
    for r in records:
        custody_rel = str(Path("custodia") / r.relative_path).replace("\\", "/")
        rows.append({
            "name": r.path.name,
            "relative_path": r.relative_path,
            "origin_path": r.origin_path,
            "human_size": human_size(r.size_bytes),
            "mime_type": r.mime_type,
            "hashes": r.hashes,
            "thumb_b64": make_thumbnail_b64(r.path, r.mime_type),
            "thumb_ext": mime_to_ext(r.mime_type),
            "icon": get_icon(r.mime_type),
            "custody_rel_path": custody_rel,
            "verify_ok": verify_map.get(str(r.relative_path)),
        })
    return rows


def build_context(
    case: CaseInfo,
    records: List[FileRecord],
    custody_dir: Path,
    verify_results: Optional[list] = None,
) -> dict:
    rows = build_rows(records, custody_dir, verify_results)
    return {
        "case": case,
        "records": records,
        "rows": rows,
        "total_size": human_size(total_bytes(records)),
    }
