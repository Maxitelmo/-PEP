import threading
from pathlib import Path
from typing import Callable

from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.message import Message
from textual.screen import Screen
from textual.widgets import Button, Checkbox, Label, RichLog, Static

from pep.core.case import CaseInfo
from pep.core.scanner import FileRecord

DEFAULT_OUTPUT = Path.home() / "PEP_output"


# ── mensajes internos ─────────────────────────────────────────────────────────

class ExportLog(Message):
    def __init__(self, text: str) -> None:
        super().__init__()
        self.text = text


class ExportDone(Message):
    pass


class ExportFailed(Message):
    def __init__(self, error: str) -> None:
        super().__init__()
        self.error = error


# ── pantalla ──────────────────────────────────────────────────────────────────

class ExportViewScreen(Screen):
    """Pantalla 3 — selección de formatos y generación de reportes."""

    CSS = """
    ExportViewScreen {
        background: #0d1117;
        align: center middle;
    }

    #panel {
        background: #161b22;
        border: solid #30363d;
        padding: 2 4;
        width: 72;
        height: auto;
    }

    #title {
        text-style: bold;
        color: #58a6ff;
        margin-bottom: 1;
    }

    #summary {
        color: #8b949e;
        margin-bottom: 2;
    }

    .section-label {
        color: #8b949e;
        margin-bottom: 1;
    }

    #fmt-row {
        height: auto;
        margin-bottom: 1;
    }

    Checkbox {
        color: #c9d1d9;
        background: transparent;
        margin-right: 3;
    }

    #output-row {
        height: auto;
        margin-bottom: 2;
    }

    #btn-output {
        background: #21262d;
        border: solid #30363d;
        color: #c9d1d9;
        height: 3;
    }

    #output-path-label {
        color: #3fb950;
        margin-top: 1;
        margin-bottom: 1;
    }

    #btn-generate {
        background: #238636;
        border: solid #2ea043;
        color: #ffffff;
    }

    #btn-generate:disabled {
        background: #21262d;
        border: solid #30363d;
        color: #8b949e;
    }

    #btn-new {
        background: #21262d;
        border: solid #30363d;
        color: #c9d1d9;
        margin-left: 2;
    }

    #btn-new:disabled { color: #8b949e; }

    #log {
        height: 14;
        border: solid #30363d;
        background: #0d1117;
        margin-top: 1;
        margin-bottom: 1;
    }

    #error-label {
        color: #f78166;
        margin-top: 1;
        height: 1;
    }

    #btn-row {
        height: auto;
        align: center middle;
    }
    """

    def __init__(self, case: CaseInfo, records: list[FileRecord],
                 on_new_case: Callable, **kwargs):
        super().__init__(**kwargs)
        self._case = case
        self._records = records
        self._on_new_case = on_new_case
        self._output_dir = DEFAULT_OUTPUT

    def compose(self) -> ComposeResult:
        from pep.core.scanner import total_bytes, human_size
        with Container(id="panel"):
            yield Static("Generar reporte", id="title")
            yield Static(
                f"Exp: {self._case.expediente}  |  "
                f"{len(self._records)} archivos  |  "
                f"{human_size(total_bytes(self._records))}",
                id="summary",
            )
            yield Label("Formatos de salida:", classes="section-label")
            with Horizontal(id="fmt-row"):
                yield Checkbox("PDF",  value=True,  id="chk-pdf")
                yield Checkbox("DOCX", value=True,  id="chk-docx")
                yield Checkbox("HTML", value=False, id="chk-html")

            yield Label("Carpeta de destino:", classes="section-label")
            with Horizontal(id="output-row"):
                yield Button("Cambiar…", id="btn-output")
            yield Static(str(self._output_dir), id="output-path-label")

            yield RichLog(id="log", highlight=True, markup=True)
            yield Static("", id="error-label")

            with Horizontal(id="btn-row"):
                yield Button("Generar y guardar", id="btn-generate", variant="success")
                yield Button("Nuevo caso", id="btn-new", disabled=True)

    # ── handlers de mensajes ──────────────────────────────────────────────────

    def on_export_log(self, msg: ExportLog) -> None:
        msg.stop()
        self.query_one("#log", RichLog).write(msg.text)

    def on_export_done(self, msg: ExportDone) -> None:
        msg.stop()
        self.query_one("#btn-new", Button).disabled = False

    def on_export_failed(self, msg: ExportFailed) -> None:
        msg.stop()
        log = self.query_one("#log", RichLog)
        log.write(f"[bold red]ERROR:[/bold red]\n{msg.error}")
        self.query_one("#error-label", Static).update("Error durante la exportación. Ver log ↑")
        self.query_one("#btn-generate", Button).disabled = False

    # ── botones ───────────────────────────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-output":
            self._pick_output()
        elif event.button.id == "btn-generate":
            self._start_export()
        elif event.button.id == "btn-new":
            self._on_new_case()

    def _pick_output(self) -> None:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        path_str = filedialog.askdirectory(title="Seleccionar carpeta de destino")
        root.destroy()
        if path_str:
            self._output_dir = Path(path_str)
            self.query_one("#output-path-label", Static).update(str(self._output_dir))

    def _start_export(self) -> None:
        formats = []
        if self.query_one("#chk-pdf",  Checkbox).value: formats.append("pdf")
        if self.query_one("#chk-docx", Checkbox).value: formats.append("docx")
        if self.query_one("#chk-html", Checkbox).value: formats.append("html")

        if not formats:
            self.query_one("#error-label", Static).update("Seleccionar al menos un formato.")
            return

        self.query_one("#btn-generate", Button).disabled = True
        self.query_one("#error-label", Static).update("")
        self.query_one("#log", RichLog).write("[dim]Iniciando exportación…[/dim]")

        threading.Thread(target=self._run_export, args=(formats,), daemon=True).start()

    def _run_export(self, formats: list[str]) -> None:
        from pathlib import Path
        from pep.core.custody import copy_to_custody, verify_custody, write_report_checksums
        from pep.reports.context import build_context

        try:
            # ── carpeta de salida ─────────────────────────────────────────────
            out_dir: Path = self._output_dir / self._case.folder_name()
            out_dir.mkdir(parents=True, exist_ok=True)
            custody_dir = out_dir / "custodia"

            # ── copia de custodia ─────────────────────────────────────────────
            self.post_message(ExportLog("Copiando material a custodia…"))
            copy_to_custody(self._records, custody_dir)
            self.post_message(ExportLog("[green]✔ Copia de custodia completada[/green]"))

            # ── verificación ──────────────────────────────────────────────────
            self.post_message(ExportLog("Verificando integridad de custodia…"))
            verify_results = verify_custody(self._records, custody_dir)
            ok_count = sum(1 for v in verify_results if v["ok"])
            self.post_message(ExportLog(
                f"[green]✔ Verificación: {ok_count}/{len(verify_results)} archivos íntegros[/green]"
            ))

            # ── contexto (thumbnails) ─────────────────────────────────────────
            self.post_message(ExportLog("Generando miniaturas y contexto…"))
            ctx = build_context(self._case, self._records, custody_dir, verify_results)
            self.post_message(ExportLog("[green]✔ Contexto preparado[/green]"))

            generated: list[Path] = []

            # ── HTML ──────────────────────────────────────────────────────────
            if "html" in formats:
                self.post_message(ExportLog("Generando HTML…"))
                from pep.reports.html_report import render_html
                p = render_html(ctx, out_dir / "reporte.html")
                generated.append(p)
                self.post_message(ExportLog(f"[green]✔ HTML[/green] → {p}"))

            # ── PDF ───────────────────────────────────────────────────────────
            if "pdf" in formats:
                self.post_message(ExportLog("Generando PDF…"))
                from pep.reports.pdf_report import render_pdf
                p = render_pdf(ctx, out_dir / "reporte.pdf")
                generated.append(p)
                self.post_message(ExportLog(f"[green]✔ PDF[/green] → {p}"))

            # ── DOCX ──────────────────────────────────────────────────────────
            if "docx" in formats:
                self.post_message(ExportLog("Generando DOCX…"))
                from pep.reports.docx_report import render_docx
                p = render_docx(ctx, out_dir / "reporte.docx")
                generated.append(p)
                self.post_message(ExportLog(f"[green]✔ DOCX[/green] → {p}"))

            # ── checksums ─────────────────────────────────────────────────────
            write_report_checksums(out_dir, generated)
            self.post_message(ExportLog("[green]✔ checksums.sha256 generado[/green]"))

            self.post_message(ExportLog(
                f"\n[bold green]Reporte guardado en:[/bold green]\n{out_dir}"
            ))
            self.post_message(ExportDone())

        except Exception as exc:
            import traceback
            self.post_message(ExportFailed(f"{exc}\n{traceback.format_exc()}"))
