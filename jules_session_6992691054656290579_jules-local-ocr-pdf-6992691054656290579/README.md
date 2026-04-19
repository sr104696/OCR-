# Local PDF OCR Desktop Shortcut

This repository provides a simple Python script and a Linux desktop shortcut to perform Optical Character Recognition (OCR) on local PDF files. It uses `ocrmypdf` under the hood to create searchable PDFs.

## Prerequisites

Before using the shortcut, you need to install system dependencies and Python packages.

### 1. Install System Dependencies

You need `tesseract-ocr` and `ghostscript`. On Debian/Ubuntu-based systems, run:

```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr ghostscript
```

*Note: You may also want to install language packs for Tesseract if you need to OCR documents in languages other than English, e.g., `tesseract-ocr-deu` for German.*

### 2. Install Python Dependencies

The script relies on `tkinter` (which is often pre-installed with Python, or installable via `sudo apt install python3-tk`) and the `ocrmypdf` Python package.

Install `ocrmypdf` using pip:

```bash
python3 -m pip install ocrmypdf
```

## Setup Instructions

To use the desktop shortcut:

1. **Locate your script**: Find the absolute path to where `ocr_pdf.py` is saved.
2. **Edit the shortcut**: Open `ocr_pdf.desktop` in a text editor and replace `/absolute/path/to/ocr_pdf.py` on the `Exec=` line with the actual absolute path to `ocr_pdf.py` on your machine.
3. **Install the shortcut**: Copy the `.desktop` file to your applications directory or desktop so it appears in your launcher.
   
   To add it to your launcher menu:
   ```bash
   cp ocr_pdf.desktop ~/.local/share/applications/
   ```

   To add it to your Desktop:
   ```bash
   cp ocr_pdf.desktop ~/Desktop/
   chmod +x ~/Desktop/ocr_pdf.desktop
   ```

## Usage

1. Launch **Local PDF OCR** from your application menu or desktop.
2. A file selection dialog will appear.
3. Choose the PDF file you wish to process.
4. The application will run OCR in the background (this may take some time depending on the length of the PDF).
5. A success message will pop up when processing is complete, and a new file ending with `_ocr.pdf` will be created in the same directory as the original file.
