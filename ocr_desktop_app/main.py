
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import io
from pathlib import Path

try:
    import fitz  # PyMuPDF
    from PIL import Image
    import pytesseract
except ImportError as e:
    missing = str(e)
    raise SystemExit(f"Missing dependency: {missing}. Install with: pip install -r requirements.txt")

APP_TITLE = "PDF OCR Desktop"
DEFAULT_DPI = 300
DEFAULT_LANG = "eng"

class OCRApp:
    def __init__(self, root):
        self.root = root
        root.title(APP_TITLE)
        root.geometry("520x320")
        root.resizable(False, False)

        self.input_path = tk.StringVar()
        self.output_dir = tk.StringVar(value=str(Path.home() / "Documents"))
        self.lang = tk.StringVar(value=DEFAULT_LANG)
        self.dpi = tk.IntVar(value=DEFAULT_DPI)

        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 12, "pady": 8}
        frm = ttk.Frame(self.root)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Select PDF to OCR", font=("Segoe UI", 12, "bold")).grid(row=0, column=0, columnspan=3, sticky="w", **pad)

        ttk.Entry(frm, textvariable=self.input_path, width=50).grid(row=1, column=0, columnspan=2, **pad)
        ttk.Button(frm, text="Browse...", command=self.browse_input).grid(row=1, column=2, **pad)

        ttk.Label(frm, text="Output folder:").grid(row=2, column=0, sticky="e", **pad)
        ttk.Entry(frm, textvariable=self.output_dir, width=38).grid(row=2, column=1, **pad)
        ttk.Button(frm, text="Choose", command=self.browse_output).grid(row=2, column=2, **pad)

        opt = ttk.LabelFrame(frm, text="Options")
        opt.grid(row=3, column=0, columnspan=3, sticky="ew", padx=12, pady=6)
        ttk.Label(opt, text="Language:").grid(row=0, column=0, padx=6, pady=6)
        ttk.Entry(opt, textvariable=self.lang, width=10).grid(row=0, column=1, padx=6)
        ttk.Label(opt, text="(eng, eng+spa, fra, etc.)").grid(row=0, column=2, sticky="w")

        ttk.Label(opt, text="DPI:").grid(row=0, column=3, padx=6)
        ttk.Spinbox(opt, from_=150, to=600, increment=50, textvariable=self.dpi, width=6).grid(row=0, column=4)

        self.progress = ttk.Progressbar(frm, mode="determinate")
        self.progress.grid(row=4, column=0, columnspan=3, sticky="ew", padx=12, pady=12)

        self.status = tk.StringVar(value="Ready")
        ttk.Label(frm, textvariable=self.status).grid(row=5, column=0, columnspan=2, sticky="w", padx=12)

        self.run_btn = ttk.Button(frm, text="Run OCR", command=self.start_ocr)
        self.run_btn.grid(row=5, column=2, padx=12, pady=6, sticky="e")

        ttk.Label(frm, text="Requires Tesseract OCR installed on your system.", foreground="#666").grid(row=6, column=0, columnspan=3, pady=10)

    def browse_input(self):
        path = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf")])
        if path:
            self.input_path.set(path)

    def browse_output(self):
        path = filedialog.askdirectory()
        if path:
            self.output_dir.set(path)

    def start_ocr(self):
        if not self.input_path.get():
            messagebox.showwarning("No file", "Please select a PDF first.")
            return
        self.run_btn.config(state="disabled")
        self.progress["value"] = 0
        threading.Thread(target=self.run_ocr, daemon=True).start()

    def run_ocr(self):
        try:
            in_path = Path(self.input_path.get())
            out_dir = Path(self.output_dir.get())
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / f"{in_path.stem}_OCR.pdf"

            self.status.set("Opening PDF...")
            doc = fitz.open(str(in_path))
            out_doc = fitz.open()
            total = len(doc)

            for i, page in enumerate(doc, start=1):
                self.status.set(f"Processing page {i}/{total}...")
                self.progress["value"] = (i-1)/total*100
                self.root.update_idletasks()

                pix = page.get_pixmap(dpi=self.dpi.get(), alpha=False)
                img_data = pix.tobytes("png")
                img = Image.open(io.BytesIO(img_data))

                # OCR to searchable PDF bytes
                pdf_bytes = pytesseract.image_to_pdf_or_hocr(
                    img, extension='pdf', lang=self.lang.get()
                )
                img_pdf = fitz.open(stream=pdf_bytes, filetype="pdf")
                out_doc.insert_pdf(img_pdf)

            self.status.set("Saving...")
            out_doc.save(str(out_path), garbage=4, deflate=True)
            out_doc.close()
            doc.close()

            self.progress["value"] = 100
            self.status.set(f"Done: {out_path.name}")
            messagebox.showinfo("Complete", f"OCR PDF saved to:\n{out_path}")
        except Exception as e:
            messagebox.showerror("Error", f"OCR failed:\n{e}")
            self.status.set("Error")
        finally:
            self.run_btn.config(state="normal")

if __name__ == "__main__":
    root = tk.Tk()
    # use native theme if available
    try:
        root.tk.call("source", "azure.tcl")
        root.tk.call("set_theme", "light")
    except:
        pass
    app = OCRApp(root)
    root.mainloop()
