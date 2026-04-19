@echo off
echo Starting Unified PDF OCR App...

:: Check if Tesseract is installed in the default location
if not exist "C:\Program Files\Tesseract-OCR\tesseract.exe" (
    echo ============================================================
    echo WARNING: Tesseract OCR not found in default location.
    echo Please ensure Tesseract is installed at:
    echo C:\Program Files\Tesseract-OCR\tesseract.exe
    echo Download it from: https://github.com/UB-Mannheim/tesseract/wiki
    echo ============================================================
    pause
)

:: Run the Python server
python main.py

pause
