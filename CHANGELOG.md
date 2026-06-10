# Changelog

All notable changes to this project will be documented in this file.  
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.0.0] — 2026-06-09

### Added
- Terminal UI (Textual) with case metadata form, real-time hash log and progress bar.
- SHA-256 and MD5 hashing with 64 KB streaming blocks.
- Recursive directory traversal with MIME detection.
- Custody copy with post-copy hash verification.
- Reports in PDF (ReportLab Platypus), DOCX (python-docx) and HTML (Jinja2).
- Hash table includes origin path and custody verification status in a single view.
- Image thumbnails (base64) embedded in HTML and DOCX reports.
- `checksums.sha256` file covering all generated report files.
- Standalone Windows executable via PyInstaller (onefile, ~40 MB).
- 30 unit and integration tests.
