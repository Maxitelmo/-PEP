import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from textual.app import ComposeResult
from textual.containers import Container
from textual.message import Message
from textual.screen import Screen
from textual.widgets import Button, ProgressBar, RichLog, Static

from pep.core.case import CaseInfo
from pep.core.scanner import FileRecord, scan_and_hash, total_bytes, human_size


# ── mensajes internos (hilo → UI) ────────────────────────────────────────────

class FileStarted(Message):
    def __init__(self, name: str) -> None:
        super().__init__()
        self.name = name


class FileDone(Message):
    def __init__(self, record: FileRecord, pct: int, files_done: int,
                 total_files: int, size_str: str) -> None:
        super().__init__()
        self.record = record
        self.pct = pct
        self.files_done = files_done
        self.total_files = total_files
        self.size_str = size_str


class HashingDone(Message):
    def __init__(self, records: list) -> None:
        super().__init__()
        self.records = records


class HashingError(Message):
    def __init__(self, error: str) -> None:
        super().__init__()
        self.error = error


# ── pantalla ──────────────────────────────────────────────────────────────────

class HashViewScreen(Screen):
    """Pantalla 2 — progreso de hasheo en tiempo real."""

    CSS = """
    HashViewScreen {
        background: #0d1117;
        align: center middle;
    }

    #panel {
        background: #161b22;
        border: solid #30363d;
        padding: 2 4;
        width: 90;
        height: 36;
    }

    #title {
        text-style: bold;
        color: #58a6ff;
        margin-bottom: 1;
    }

    #case-info {
        color: #8b949e;
        margin-bottom: 1;
    }

    #log {
        height: 18;
        border: solid #30363d;
        background: #0d1117;
        margin-bottom: 1;
    }

    #progress-bar {
        margin-bottom: 0;
    }

    #status-label {
        color: #8b949e;
        margin-bottom: 1;
    }

    #btn-row {
        align: center middle;
        height: 3;
    }

    #btn-export {
        background: #238636;
        border: solid #2ea043;
        color: #ffffff;
    }

    #btn-export:disabled {
        background: #21262d;
        border: solid #30363d;
        color: #8b949e;
    }
    """

    def __init__(self, case: CaseInfo, source: Path,
                 on_done: Callable[[CaseInfo, list[FileRecord]], None], **kwargs):
        super().__init__(**kwargs)
        self._case = case
        self._source = source
        self._on_done = on_done
        self._records: list[FileRecord] = []

    def compose(self) -> ComposeResult:
        with Container(id="panel"):
            yield Static("Calculando hashes…", id="title")
            yield Static(
                f"Exp: {self._case.expediente}  |  {self._case.operador}  |  "
                f"Algoritmos: {', '.join(self._case.algoritmos).upper()}",
                id="case-info",
            )
            yield RichLog(id="log", highlight=True, markup=True)
            yield ProgressBar(total=100, show_eta=False, id="progress-bar")
            yield Static("Iniciando…", id="status-label")
            with Container(id="btn-row"):
                yield Button("Generar reporte →", id="btn-export", disabled=True)

    def on_mount(self) -> None:
        threading.Thread(target=self._run_hashing, daemon=True).start()

    # ── handlers de mensajes (corren en el hilo principal de Textual) ─────────

    def on_file_started(self, msg: FileStarted) -> None:
        msg.stop()
        self.query_one("#log", RichLog).write(
            f"[dim]>[/dim] [cyan]{msg.name}[/cyan]"
        )

    def on_file_done(self, msg: FileDone) -> None:
        msg.stop()
        log = self.query_one("#log", RichLog)
        for alg, val in msg.record.hashes.items():
            log.write(f"  [dim]{alg.upper()}[/dim] [green]{val}[/green]")
        self.query_one("#status-label", Static).update(
            f"{msg.files_done}/{msg.total_files} archivos  |  {msg.size_str} procesados"
        )
        self.query_one("#progress-bar", ProgressBar).update(progress=msg.pct)

    def on_hashing_done(self, msg: HashingDone) -> None:
        msg.stop()  # evita que el mensaje suba al App
        self._records = msg.records
        log = self.query_one("#log", RichLog)
        log.write(
            f"\n[bold green]✔ Completado[/bold green]  "
            f"{len(self._records)} archivos  |  {human_size(total_bytes(self._records))}"
        )
        self.query_one("#title", Static).update("Hashing completado")
        self.query_one("#progress-bar", ProgressBar).update(progress=100)
        self.query_one("#btn-export", Button).disabled = False

    def on_hashing_error(self, msg: HashingError) -> None:
        msg.stop()
        self.query_one("#log", RichLog).write(f"[bold red]ERROR: {msg.error}[/bold red]")
        self.query_one("#status-label", Static).update("Error durante el hashing.")

    # ── hilo de trabajo ───────────────────────────────────────────────────────

    def _run_hashing(self) -> None:
        try:
            from pep.core.scanner import _collect_files

            files = _collect_files(self._source)
            total = len(files)
            total_sz = sum(f.stat().st_size for f in files if f.is_file())
            processed_files = 0
            processed_sz = 0

            def on_file_start(path: Path) -> None:
                self.post_message(FileStarted(path.name))

            def on_file_done(record: FileRecord) -> None:
                nonlocal processed_files, processed_sz
                processed_files += 1
                processed_sz += record.size_bytes
                pct = int(processed_sz / total_sz * 100) if total_sz else 100
                self.post_message(FileDone(
                    record=record,
                    pct=pct,
                    files_done=processed_files,
                    total_files=total,
                    size_str=human_size(processed_sz),
                ))

            records = scan_and_hash(
                self._source,
                self._case.algoritmos,
                on_file_start=on_file_start,
                on_file_done=on_file_done,
            )
            self.post_message(HashingDone(records))

        except Exception as exc:
            self.post_message(HashingError(str(exc)))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-export":
            self._on_done(self._case, self._records)
