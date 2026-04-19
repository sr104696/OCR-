
# PDF OCR Desktop App

A simple cross-platform desktop app. Select a PDF, it creates a searchable OCR'd PDF.

## Features
- Tkinter GUI – no browser needed
- Uses Tesseract OCR via pytesseract
- Renders each page at 300 DPI (configurable)
- Outputs `_OCR.pdf` in your chosen folder
- Supports multiple languages (eng, spa, fra, deu, etc.)

## Setup

1. Install Python 3.9+
2. Install Tesseract OCR:
   - **Windows**: https://github.com/UB-Mannheim/tesseract/wiki → install, then add to PATH
   - **macOS**: `brew install tesseract`
   - **Linux**: `sudo apt install tesseract-ocr`
3. Install Python deps:
   ```bash
   pip install -r requirements.txt
   ```

## Run
```bash
python main.py
```

1. Click "Browse..." and pick your PDF
2. Choose output folder
3. Set language (default: eng)
4. Click "Run OCR"

The app creates a new PDF with hidden searchable text layered over the original images.

## Notes
- First run may be slow – Tesseract processes each page
- For best accuracy, use 300-400 DPI
- Install additional Tesseract language packs for non-English: e.g., `tesseract-ocr-spa`
- No internet required after install

## Build as executable (optional)
```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "PDF-OCR" main.py
```

License: MIT
