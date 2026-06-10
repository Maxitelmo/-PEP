import mimetypes
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

from pep.core.hasher import hash_file


@dataclass
class FileRecord:
    path: Path                      # ruta absoluta original
    relative_path: str              # relativa al origen entregado por el operador
    origin_path: str                # ruta absoluta de origen como string (para el reporte)
    size_bytes: int
    mime_type: str
    hashes: Dict[str, str] = field(default_factory=dict)


def scan_and_hash(
    source: Path,
    algorithms: List[str],
    on_file_start: Optional[Callable[[Path], None]] = None,
    on_file_done: Optional[Callable[[FileRecord], None]] = None,
    on_progress: Optional[Callable[[int, int], None]] = None,
) -> List[FileRecord]:
    """
    Traversal recursivo de source (archivo o carpeta).
    Devuelve lista de FileRecord con hashes calculados.
    """
    files = _collect_files(source)
    records: List[FileRecord] = []

    for path in files:
        if on_file_start:
            on_file_start(path)

        mime, _ = mimetypes.guess_type(str(path))
        rel = str(path.relative_to(source) if source.is_dir() else path.name)

        hashes = hash_file(path, algorithms, on_progress)

        record = FileRecord(
            path=path,
            relative_path=rel,
            origin_path=str(path.resolve()),
            size_bytes=path.stat().st_size,
            mime_type=mime or "application/octet-stream",
            hashes=hashes,
        )
        records.append(record)

        if on_file_done:
            on_file_done(record)

    return records


def _collect_files(source: Path) -> List[Path]:
    if source.is_file():
        return [source]
    return sorted(p for p in source.rglob("*") if p.is_file())


def total_bytes(records: List[FileRecord]) -> int:
    return sum(r.size_bytes for r in records)


def human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} PB"
