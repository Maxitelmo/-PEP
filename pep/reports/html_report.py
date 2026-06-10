import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader


def _template_dir() -> Path:
    """Devuelve el directorio de templates, compatible con exe frozen (PyInstaller)."""
    if getattr(sys, "frozen", False):
        # En exe PyInstaller, los datas se extraen a sys._MEIPASS
        return Path(sys._MEIPASS) / "pep" / "reports" / "templates"
    return Path(__file__).parent / "templates"


def render_html(context: dict, output_path: Path) -> Path:
    tpl_dir = _template_dir()
    env = Environment(loader=FileSystemLoader(str(tpl_dir)), autoescape=True)
    tmpl = env.get_template("report.html.j2")
    html = tmpl.render(**context)
    output_path.write_text(html, encoding="utf-8")
    return output_path
