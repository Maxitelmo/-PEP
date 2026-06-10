import hashlib
from pathlib import Path
from typing import Callable, Dict, List, Optional

BLOCK_SIZE = 65536  # 64 KB


def hash_file(
    path: Path,
    algorithms: List[str],
    progress_callback: Optional[Callable[[int, int], None]] = None,
) -> Dict[str, str]:
    """
    Calcula los hashes solicitados para un archivo.
    progress_callback(bytes_procesados, total_bytes)
    """
    hashers = {alg: hashlib.new(alg) for alg in algorithms}
    total = path.stat().st_size
    processed = 0

    with open(path, "rb") as f:
        while chunk := f.read(BLOCK_SIZE):
            for h in hashers.values():
                h.update(chunk)
            processed += len(chunk)
            if progress_callback:
                progress_callback(processed, total)

    return {alg: h.hexdigest() for alg, h in hashers.items()}
