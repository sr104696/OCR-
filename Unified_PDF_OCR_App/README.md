# Unified PDF OCR App

A local web application that converts scanned PDFs into searchable PDFs using Tesseract OCR. It runs completely locally with no data sent to external servers.

## Features
- Clean drag-and-drop web interface (opens automatically in your browser)
- Real-time progress bar tracking the OCR process page by page
- Automatically downloads the finished, searchable PDF directly to your Downloads folder
- Built on FastAPI, PyMuPDF, and Tesseract

## Prerequisites (Windows)

1. **Install Tesseract OCR:**
   - Download the Windows installer from: [UB-Mannheim/tesseract/wiki](https://github.com/UB-Mannheim/tesseract/wiki)
   - Important: Keep the default installation directory: `C:\Program Files\Tesseract-OCR`

2. **Install Python:**
   - Ensure Python 3.9+ is installed and in your PATH.

## Installation

1. Open a terminal or command prompt in this directory (`Unified_PDF_OCR_App`).
2. Install the required Python packages:
   ```cmd
   pip install -r requirements.txt
   ```

## Creating a Desktop Shortcut

To make it easy to start the app, you can create a shortcut on your Desktop:

```cmd
python create_shortcut.py
```

This will create a link named "PDF OCR App" on your desktop.

## Running the App

You can run the app in two ways:

1. Double-click `run_app.bat` (or use the Desktop shortcut if you created it).
2. Or manually run:
   ```cmd
   python main.py
   ```

The application will automatically start a local server and open your default web browser to the application interface.
