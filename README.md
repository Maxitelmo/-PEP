# #PEP — Hash de Potencial Elemento Probatorio

A forensic hashing tool for generating chain-of-custody reports from files and
directory trees. Designed for use by public prosecutors' offices and digital
forensics practitioners in Argentina.

---

## What it does

1. Accepts a single file or a directory tree as input.
2. Computes SHA-256 and/or MD5 digests for every file using 64 KB streaming
   blocks (no full-file buffering).
3. Creates a **custody copy** — an exact structural replica of the source
   material — and verifies the copy against the original digests.
4. Generates a report (PDF, DOCX and/or HTML) containing:
   - Case metadata (case number, office, operator, timestamp).
   - Hash table with origin path, file size, computed digests and custody
     verification status per file.
   - Image thumbnails for supported formats.
5. Writes a `checksums.sha256` file covering the generated report files
   themselves.

Output is written to `<output_dir>/<expediente>_<timestamp>/`.

---

## Why two algorithms

SHA-256 is the current standard for forensic integrity verification. MD5 is
included for compatibility with older chain-of-custody documentation that
requires it. Neither digest is stored inside the report it describes — doing so
would invalidate the hash before the file is written.

---

## Installation

**Requirements:** Python 3.10+

```bash
git clone https://github.com/<user>/pep.git
cd pep
pip install -r requirements.txt
python main.py
```

A pre-built Windows executable is available on the
[Releases](../../releases) page (`PEP.exe`, ~40 MB, no installation required).

---

## Usage

Run `PEP.exe` (Windows) or `python main.py` and fill in the case form:

| Field | Description |
|---|---|
| Expediente | Case or file number |
| Oficina | Office or unit |
| Operador | Name of the operator performing the hash |
| Descripción | Brief description of the material |
| Algoritmos | SHA-256, MD5 or both |

Select a file or directory, then choose the output formats and destination
folder before generating the report.

---

## Project structure

```
pep/
  core/
    hasher.py       # streaming hash computation
    scanner.py      # recursive traversal and FileRecord dataclass
    custody.py      # custody copy, verification, checksums.sha256
    case.py         # CaseInfo dataclass
  reports/
    context.py      # builds the template data dict from FileRecords
    html_report.py  # Jinja2 → HTML
    pdf_report.py   # ReportLab Platypus → PDF
    docx_report.py  # python-docx → DOCX
    exporter.py     # orchestrates custody + report generation
    templates/
      report.html.j2
      report_pdf.html.j2
  ui/
    app.py          # Textual App
    screens/
      case_form.py
      hash_view.py
      export_view.py
  utils/
    thumbnailer.py  # Pillow thumbnails (base64)
    timestamps.py   # ISO 8601 with local UTC offset
tests/
  test_core.py
  test_reports.py
  test_context.py
main.py
pep.spec            # PyInstaller spec
```

---

## Running tests

```bash
pip install pytest pillow
pytest tests/ -q
```

Expected output: 30 passed.

---

## Building the executable

```bash
pip install pyinstaller
pyinstaller pep.spec --clean
```

Output: `dist/PEP.exe`.

---

## Technical notes

- **Block size:** 64 KB (`hasher.BLOCK_SIZE`). Balances memory pressure against
  system-call overhead for files ranging from a few bytes to several gigabytes.
- **Frozen path resolution:** when running as a PyInstaller onefile executable,
  Jinja2 templates are resolved via `sys._MEIPASS` rather than `__file__`.
- **Thread safety:** the Textual UI runs hashing and export in daemon threads.
  All UI updates go through Textual's message bus (`post_message`) — direct
  widget access from worker threads is never performed.

---

## License

[MIT](LICENSE)
