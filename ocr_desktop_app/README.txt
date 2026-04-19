Local OCR PDF App (Searchable PDF)

What it does
- Runs a local web app.
- You upload a PDF.
- Server runs OCRmyPDF (Tesseract-based) to produce a searchable PDF.
- You download the OCR'd PDF.

Prereqs (system)
- Python 3.10+
- Tesseract installed and on PATH
- Ghostscript installed (often required by OCRmyPDF)

Install (python)
- python -m venv .venv
- .venv\Scripts\activate  (Windows)  OR  source .venv/bin/activate (macOS/Linux)
- pip install -r requirements.txt

Run
- uvicorn app:app --host 127.0.0.1 --port 5000
- Open http://127.0.0.1:5000

Notes
- OCRmyPDF must be available. We install it via pip.
- On Windows, you may need to install Tesseract separately.

