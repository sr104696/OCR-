# Swoosh OCR App - Fixed Version

## What's fixed
1. **Static folder crash** - created /static and server now mounts it correctly (was RuntimeError: Directory 'static' does not exist)
2. **Filename collisions** - outputs now use UUID: outputs/{job_id}_{original}_ocr.pdf
3. **Better errors** - SSE now forwards actual Python exception to frontend
4. **Auto-create folders** - uploads/, outputs/, static/ are made on startup

## How to run (Windows)
1. Install requirements:
   pip install fastapi uvicorn sse-starlette pymupdf pillow pytesseract
2. Install Tesseract OCR to C:\Program Files\Tesseract-OCR\ (or edit path in ocr_server.py)
3. Double-click runner.bat
4. Open http://127.0.0.1:8000

## Structure
fixed_ocr_app/
  ocr_server.py
  runner.bat
  static/index.html
  uploads/
  outputs/
