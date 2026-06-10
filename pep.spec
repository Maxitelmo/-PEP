# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec para #PEP — Potencial Elemento Probatorio
Genera un ejecutable único (onefile) para Windows.
"""

import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

block_cipher = None

# ── recolectar todos los submodulos/datos de rich y textual ───────────────────
rich_datas,      rich_binaries,      rich_hiddenimports      = collect_all("rich")
textual_datas,   textual_binaries,   textual_hiddenimports   = collect_all("textual")
reportlab_datas, reportlab_binaries, reportlab_hiddenimports = collect_all("reportlab")

# ── datos a incluir ───────────────────────────────────────────────────────────
added_files = [
    # templates de reportes
    ("pep/reports/templates/*.j2", "pep/reports/templates"),
]

# ── análisis ──────────────────────────────────────────────────────────────────
a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[] + rich_binaries + textual_binaries + reportlab_binaries,
    datas=added_files + rich_datas + textual_datas + reportlab_datas,
    hiddenimports=(
        rich_hiddenimports
        + textual_hiddenimports
        + reportlab_hiddenimports
        + [
            # reportes
            "jinja2",
            "jinja2.ext",
            "docx",
            "docx.shared",
            "PIL",
            "PIL.Image",
            # stdlib necesarios en frozen
            "tkinter",
            "tkinter.filedialog",
            "mimetypes",
            "hashlib",
            "threading",
        ]
    ),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["matplotlib", "numpy", "pandas", "scipy"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="PEP",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,          # True = ventana de terminal (necesaria para Textual TUI)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
