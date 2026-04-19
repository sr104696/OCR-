import tkinter as tk
from tkinter import filedialog, messagebox
import subprocess
import os
import sys

def process_pdf(input_path):
    """Processes a PDF using ocrmypdf and returns the output path or raises an Exception."""
    if not input_path.lower().endswith(".pdf"):
        raise ValueError("Selected file is not a PDF.")

    output_path = input_path[:-4] + "_ocr.pdf"
    
    # Run ocrmypdf
    try:
        # Use a list of arguments to avoid shell injection
        # --force-ocr is useful to ensure OCR is performed even if text is present
        # --optimize 1 for some optimization
        command = [
            "ocrmypdf",
            "--force-ocr",
            "--optimize", "1",
            input_path,
            output_path
        ]
        
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        return output_path
    except subprocess.CalledProcessError as e:
        error_msg = f"OCR failed with return code {e.returncode}.\n\nError output:\n{e.stderr}"
        raise Exception(error_msg)
    except FileNotFoundError:
        raise Exception("ocrmypdf command not found. Please ensure it is installed and in your PATH.")


def select_and_process():
    """Opens a file dialog to select a PDF and processes it."""
    root = tk.Tk()
    root.withdraw() # Hide the main window
    
    # Open file dialog
    input_path = filedialog.askopenfilename(
        title="Select PDF for OCR",
        filetypes=[("PDF Files", "*.pdf")]
    )
    
    if not input_path:
        # User cancelled
        sys.exit(0)
        
    try:
        output_path = process_pdf(input_path)
        messagebox.showinfo("Success", f"OCR processing complete.\nSaved to:\n{output_path}")
    except Exception as e:
        messagebox.showerror("Error", str(e))
    finally:
        root.destroy()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test-mode":
        # Test mode: process file passed as argument without UI
        if len(sys.argv) < 3:
            print("Usage for test mode: python ocr_pdf.py --test-mode <input_pdf>")
            sys.exit(1)
        try:
            out = process_pdf(sys.argv[2])
            print(f"Test Success. Output: {out}")
        except Exception as e:
            print(f"Test Error: {e}")
            sys.exit(1)
    else:
        select_and_process()
