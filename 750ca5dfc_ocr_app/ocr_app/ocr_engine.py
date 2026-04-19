"""
ocr_engine.py — OCRmyPDF subprocess logic.

Public API:
    run_ocr(input_path, output_path, log_callback, done_callback, error_callback)
    check_tesseract() -> (bool, str)
"""

import subprocess
import shutil


def check_tesseract() -> tuple[bool, str]:
    """Return (found: bool, version_or_error: str)."""
    tesseract = shutil.which("tesseract")
    if not tesseract:
        return False, (
            "Tesseract OCR not found on PATH.\n"
            "Install it before running OCR:\n"
            "  Windows : https://github.com/UB-Mannheim/tesseract/wiki\n"
            "  macOS   : brew install tesseract\n"
            "  Linux   : sudo apt install tesseract-ocr"
        )
    try:
        result = subprocess.run(
            ["tesseract", "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        version_line = (result.stdout or result.stderr or "").splitlines()[0]
        return True, version_line
    except Exception as e:
        return False, f"Tesseract found but failed to query version: {e}"


def run_ocr(
    input_path: str,
    output_path: str,
    log_callback,
    done_callback,
    error_callback,
) -> None:
    """Run OCRmyPDF as a subprocess, streaming output to log_callback.

    Designed to be called from a background thread — never blocks the GUI.

    Args:
        input_path:     Path to the source PDF.
        output_path:    Destination path for the OCR'd PDF.
        log_callback:   Called with each output line: log_callback(line: str)
        done_callback:  Called with no args on success (returncode == 0).
        error_callback: Called with an error string on failure.
    """
    cmd = [
        "ocrmypdf",
        "--language", "eng",
        "--output-type", "pdf",
        "--deskew",
        "--clean",
        "--optimize", "1",
        "--quiet",
        input_path,
        output_path,
    ]

    log_callback(f"$ {' '.join(cmd)}")

    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        for line in proc.stdout:
            stripped = line.rstrip()
            if stripped:
                log_callback(stripped)

        proc.wait()

        if proc.returncode == 0:
            done_callback()
        else:
            error_callback(
                f"OCRmyPDF exited with code {proc.returncode}. "
                "Check the log above for details."
            )

    except FileNotFoundError:
        error_callback(
            "ocrmypdf not found. Make sure it is installed:\n"
            "  pip install ocrmypdf"
        )
    except Exception as e:
        error_callback(f"Unexpected error running OCRmyPDF: {e}")
