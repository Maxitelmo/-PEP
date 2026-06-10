from pathlib import Path
from typing import Callable

from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.screen import Screen
from textual.widgets import Button, Checkbox, Input, Label, Static


class CaseFormScreen(Screen):
    """Pantalla 1 — datos del caso y selección de fuente."""

    CSS = """
    CaseFormScreen {
        background: #0d1117;
        align: center middle;
    }

    #panel {
        background: #161b22;
        border: solid #30363d;
        padding: 1 3;
        width: 80;
        height: auto;
    }

    #title {
        text-style: bold;
        color: #58a6ff;
    }

    #subtitle {
        color: #8b949e;
        margin-bottom: 1;
    }

    .field-label {
        color: #8b949e;
    }

    Input {
        background: #0d1117;
        border: solid #30363d;
        color: #c9d1d9;
        height: 3;
    }

    Input:focus {
        border: solid #58a6ff;
    }

    #algo-row {
        height: 3;
        margin-top: 1;
    }

    #algo-label {
        color: #8b949e;
        margin-right: 2;
        width: 12;
    }

    Checkbox {
        color: #c9d1d9;
        background: transparent;
        margin-right: 2;
    }

    #btn-row {
        margin-top: 1;
        height: 3;
        align: center middle;
    }

    Button {
        margin: 0 1;
    }

    #btn-file {
        background: #21262d;
        border: solid #30363d;
        color: #c9d1d9;
    }

    #btn-dir {
        background: #21262d;
        border: solid #30363d;
        color: #c9d1d9;
    }

    #btn-file:hover, #btn-dir:hover {
        background: #30363d;
    }

    #source-label {
        color: #3fb950;
        margin-top: 1;
        text-align: center;
    }

    #error-label {
        color: #f78166;
        margin-top: 0;
        text-align: center;
        height: 1;
    }
    """

    def __init__(self, on_proceed: Callable, **kwargs):
        super().__init__(**kwargs)
        self._on_proceed = on_proceed
        self._source_path: Path | None = None

    def compose(self) -> ComposeResult:
        with Container(id="panel"):
            yield Static("#PEP — Potencial Elemento Probatorio", id="title")
            yield Static("Nueva sesión de hashing forense", id="subtitle")

            yield Label("Número de expediente", classes="field-label")
            yield Input(placeholder="Ej: MPF-2026/001", id="inp-expediente")

            yield Label("Oficina", classes="field-label")
            yield Input(placeholder="Ej: UFI 3 — Cibercrimen", id="inp-oficina")

            yield Label("Operador", classes="field-label")
            yield Input(placeholder="Nombre y apellido", id="inp-operador")

            yield Label("Descripción del material", classes="field-label")
            yield Input(placeholder="Ej: Teléfono celular Samsung incautado", id="inp-descripcion")

            with Horizontal(id="algo-row"):
                yield Label("Algoritmos:", id="algo-label")
                yield Checkbox("SHA-256", value=True, id="chk-sha256")
                yield Checkbox("MD5", value=True, id="chk-md5")

            with Horizontal(id="btn-row"):
                yield Button("📄  Agregar archivo", id="btn-file", variant="default")
                yield Button("📁  Agregar carpeta", id="btn-dir", variant="default")

            yield Static("", id="source-label")
            yield Static("", id="error-label")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-file":
            self._pick_path(folder=False)
        elif event.button.id == "btn-dir":
            self._pick_path(folder=True)

    def _pick_path(self, folder: bool) -> None:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)

        if folder:
            path_str = filedialog.askdirectory(title="Seleccionar carpeta a hashear")
        else:
            path_str = filedialog.askopenfilename(title="Seleccionar archivo a hashear")

        root.destroy()

        if path_str:
            self._source_path = Path(path_str)
            self.query_one("#source-label", Static).update(f"✔  {self._source_path}")
            self.query_one("#error-label", Static).update("")
            self._try_proceed()

    def _try_proceed(self) -> None:
        error = self.query_one("#error-label", Static)

        expediente = self.query_one("#inp-expediente", Input).value.strip()
        oficina    = self.query_one("#inp-oficina",    Input).value.strip()
        operador   = self.query_one("#inp-operador",   Input).value.strip()
        descripcion= self.query_one("#inp-descripcion",Input).value.strip()

        if not expediente:
            error.update("El número de expediente es obligatorio.")
            return
        if not operador:
            error.update("El operador es obligatorio.")
            return
        if not self._source_path:
            error.update("Debe seleccionar un archivo o carpeta.")
            return

        algorithms = []
        if self.query_one("#chk-sha256", Checkbox).value:
            algorithms.append("sha256")
        if self.query_one("#chk-md5", Checkbox).value:
            algorithms.append("md5")
        if not algorithms:
            error.update("Debe seleccionar al menos un algoritmo.")
            return

        from pep.core.case import CaseInfo
        case = CaseInfo(
            expediente=expediente,
            oficina=oficina or "—",
            operador=operador,
            descripcion=descripcion or "—",
            algoritmos=algorithms,
        )
        self._on_proceed(case, self._source_path)

    def on_input_submitted(self, _) -> None:
        self._try_proceed()
