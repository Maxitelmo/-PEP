from dataclasses import dataclass, field
from typing import List
from pep.utils.timestamps import now_iso


@dataclass
class CaseInfo:
    expediente: str
    oficina: str
    operador: str
    descripcion: str
    algoritmos: List[str] = field(default_factory=lambda: ["sha256", "md5"])
    timestamp_inicio: str = field(default_factory=now_iso)

    def folder_name(self) -> str:
        """Return a filesystem-safe output folder name derived from this case."""
        safe_exp = self.expediente.replace("/", "-").replace("\\", "-").strip()
        # Use the already-recorded timestamp so repeated calls give the same name.
        stamp = self.timestamp_inicio.replace(":", "").replace("-", "").replace("+", "")[:15]
        return f"{safe_exp}_{stamp}"
