# Local OCR Processor (Upload -> Searchable PDF)

This is a small **local** web app.

## What it does

Upload a PDF or image and it returns a **searchable/OCR'd PDF**.

## Install (macOS / Linux)

### 1) System dependencies

You need **Tesseract** and **Ghostscript**.

- macOS (Homebrew)

```bash
brew install tesseract ghostscript
```

- Ubuntu/Debian

```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr ghostscript
```

### 2) Python deps

Create a venv and install:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open:

- http://127.0.0.1:8000

## Notes

- Language defaults to `eng`. For multiple languages use `eng+spa` etc.
- For large PDFs, OCR can take a while.
- Output is placed under `output/`.
