from pathlib import Path

from textual.app import App, ComposeResult
from textual.widgets import Footer

from pep.core.case import CaseInfo
from pep.core.scanner import FileRecord
from pep.ui.screens.case_form import CaseFormScreen
from pep.ui.screens.hash_view import HashViewScreen
from pep.ui.screens.export_view import ExportViewScreen


class PEPApp(App):
    """#PEP — Potencial Elemento Probatorio."""

    TITLE = "#PEP"
    SUB_TITLE = "Herramienta forense de hashing"
    CSS = """
    Screen { background: #0d1117; }
    Footer { background: #161b22; color: #8b949e; }
    """
    BINDINGS = [("q", "quit", "Salir"), ("ctrl+c", "quit", "Salir")]

    def on_mount(self) -> None:
        self._show_case_form()

    def compose(self) -> ComposeResult:
        yield Footer()

    def _show_case_form(self) -> None:
        self.push_screen(CaseFormScreen(on_proceed=self._on_case_ready))

    def _on_case_ready(self, case: CaseInfo, source: Path) -> None:
        self.push_screen(
            HashViewScreen(
                case=case,
                source=source,
                on_done=self._go_to_export,
            )
        )

    def _go_to_export(self, case: CaseInfo, records: list[FileRecord]) -> None:
        self.push_screen(
            ExportViewScreen(
                case=case,
                records=records,
                on_new_case=self._restart,
            )
        )

    def _restart(self) -> None:
        # limpia el stack y vuelve al inicio
        while len(self.screen_stack) > 1:
            self.pop_screen()
        self.pop_screen()
        self._show_case_form()
