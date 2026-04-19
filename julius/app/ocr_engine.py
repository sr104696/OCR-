import os
import shutil
import subprocess
from pathlib import Path

import fitz  # PyMuPDF


def check_tesseract_installed():
    """Return (ok, message)."""
    exe = shutil.which('tesseract')
    if not exe:
        return False, (
            'Tesseract was not found on your PATH.\n\n'
            'Install it, then ensure the `tesseract` command works in a terminal.\n'
            'Windows users usually need to add the install folder to PATH.'
        )
    return True, exe


def pdf_has_text_layer(pdf_path, min_chars_threshold=50):
    """Heuristic: if extracted text length across all pages exceeds threshold, consider it a text-layer PDF."""
    pdf_path = Path(pdf_path)
    doc = fitz.open(str(pdf_path))
    total = 0
    for page in doc:
        try:
            total += len((page.get_text() or '').strip())
        except Exception:
            pass
    doc.close()
    return total >= int(min_chars_threshold)


def run_ocrmypdf(input_pdf, output_pdf, log_cb=None):
    input_pdf = Path(input_pdf)
    output_pdf = Path(output_pdf)

    # We call the ocrmypdf CLI via subprocess as required
    cmd = [
        'ocrmypdf',
        '--skip-text',
        '--force-ocr',
        '--output-type',
        'pdf',
        str(input_pdf),
        str(output_pdf),
    ]

    if log_cb:
        log_cb('Command: ' + ' '.join(cmd))

    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    out_lines = []
    if proc.stdout is not None:
        for line in proc.stdout:
            line_str = line.rstrip('\n')
            out_lines.append(line_str)
            if log_cb and line_str.strip():
                log_cb(line_str)

    rc = proc.wait()
    if rc != 0:
        raise RuntimeError('OCRmyPDF failed with exit code ' + str(rc) + '\n' + '\n'.join(out_lines[-30:]))

    if not output_pdf.exists():
        raise RuntimeError('OCRmyPDF completed but output file was not created: ' + str(output_pdf))


def extract_text_pymupdf(pdf_path):
    pdf_path = Path(pdf_path)
    doc = fitz.open(str(pdf_path))
    parts = []
    for i, page in enumerate(doc, start=1):
        txt = page.get_text() or ''
        parts.append('--- Page ' + str(i) + ' ---\n')
        parts.append(txt)
        parts.append('\n')
    doc.close()
    return ''.join(parts)
