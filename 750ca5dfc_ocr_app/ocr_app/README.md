# PDF OCR Tool

A desktop app that detects whether a PDF already has a text layer, runs OCRmyPDF if not,
and saves both a searchable PDF and a plain `.txt` file to a folder of your choice.

---

## Prerequisites

### 1. Python 3.10+
Download from https://www.python.org/downloads/

### 2. Tesseract OCR  *(required for image-only PDFs)*

| OS | Command / Link |
|----|----------------|
| **Windows** | Download installer from https://github.com/UB-Mannheim/tesseract/wiki — tick "Add to PATH" during install |
| **macOS** | `brew install tesseract` |
| **Ubuntu / Debian** | `sudo apt install tesseract-ocr` |
| **Fedora / RHEL** | `sudo dnf install tesseract` |

Verify install: `tesseract --version`

---

## Installation

```bash
pip install -r requirements.txt
```

> **Note:** `tkinterdnd2` enables drag-and-drop. If it fails to install on your system,
> remove it from `requirements.txt` and reinstall — the app will fall back to the Browse
> button automatically.

---

## Running the App

```bash
python main.py
```

---

## Usage

1. **Select a PDF** — drag and drop onto the drop zone, or click **Browse PDF**.
2. *(Optional)* Click **Output Folder** to choose where files are saved. Defaults to the
   same folder as the input PDF.
3. Click **Run OCR**.
4. Watch the log. When done, click **Open Output Folder** to see your files.

### Output files

| File | Description |
|------|-------------|
| `{name}_ocr.pdf` | Searchable PDF (OCR'd or original copy if text was already present) |
| `{name}_text.txt` | Plain text extracted page by page |

---

## Notes

- OCR is skipped automatically if the PDF already has more than 100 characters of
  extractable text. The original file is copied as-is and text is extracted directly.
- `ocrmypdf` runs with `--deskew --clean --optimize 1` for best results on scanned docs.
- The GUI never freezes — OCR runs in a background thread.
- `tkinterdnd2` is **optional**. The app works without it (Browse button only).
