# PDF OCR Utility

A small desktop app that:

- Detects whether an input PDF already has a text layer
- If not, runs OCR via **OCRmyPDF** (CLI call)
- Extracts text via **PyMuPDF (fitz)**
- Outputs:
  - a searchable PDF: `*_searchable.pdf`
  - a text file: `*.txt`

## Prerequisites

- Python 3.10+
- **Tesseract OCR** installed and available on your PATH
- Ghostscript is typically required by OCRmyPDF (platform dependent)

## Install

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
```

## Run

```bash
python main.py
```

## Notes

- If the PDF already contains a text layer, the app skips OCR and just copies it to the output as `*_searchable.pdf`.
- OCR is run through the `ocrmypdf` command via subprocess.
