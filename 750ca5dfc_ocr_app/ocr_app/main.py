"""
main.py — PDF OCR Tool entry point.

CustomTkinter GUI. Dark mode. Drag-and-drop via tkinterdnd2 (optional).
All long-running work runs in daemon threads; the GUI never freezes.
"""

import threading
import os
import sys
import shutil
import customtkinter as ctk
from tkinter import filedialog, messagebox

from pdf_utils import has_text_layer, extract_text
from ocr_engine import run_ocr, check_tesseract

# ── Drag-and-drop (optional) ────────────────────────────────────────────────
try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    DND_AVAILABLE = True
except ImportError:
    DND_AVAILABLE = False

# ── Theme ───────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# The base class switches depending on whether tkinterdnd2 is present
_BASE = TkinterDnD.Tk if DND_AVAILABLE else ctk.CTk


class App(_BASE):
    def __init__(self):
        super().__init__()
        self.title("PDF OCR Tool")
        self.geometry("820x560")
        self.minsize(640, 480)
        self.resizable(True, True)

        self.input_path: str | None = None
        self.output_dir: str | None = None

        self._build_ui()
        self._check_tesseract_on_startup()

    # ── UI construction ──────────────────────────────────────────────────────

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)  # log box expands

        # ── Row 0: Drop zone ────────────────────────────────────────────────
        self.drop_frame = ctk.CTkFrame(
            self, height=90, corner_radius=12,
            border_width=2, border_color="#3a7ebf",
        )
        self.drop_frame.grid(row=0, column=0, padx=20, pady=(18, 6), sticky="ew")
        self.drop_frame.grid_columnconfigure(0, weight=1)

        drop_hint = (
            "Drag & Drop a PDF here  —  or  —  click Browse"
            if DND_AVAILABLE else
            "Click Browse to select a PDF"
        )
        self.drop_label = ctk.CTkLabel(
            self.drop_frame, text=drop_hint,
            font=ctk.CTkFont(size=14),
        )
        self.drop_label.grid(row=0, column=0, pady=(12, 4))

        self.browse_btn = ctk.CTkButton(
            self.drop_frame, text="Browse PDF", width=140,
            command=self._browse_pdf,
        )
        self.browse_btn.grid(row=1, column=0, pady=(0, 12))

        if DND_AVAILABLE:
            self.drop_frame.drop_target_register(DND_FILES)
            self.drop_frame.dnd_bind("<<Drop>>", self._on_drop)

        # ── Row 1: Output folder picker ─────────────────────────────────────
        row1 = ctk.CTkFrame(self, fg_color="transparent")
        row1.grid(row=1, column=0, padx=20, pady=4, sticky="ew")
        row1.grid_columnconfigure(1, weight=1)

        self.out_btn = ctk.CTkButton(
            row1, text="Output Folder", width=140,
            command=self._pick_output,
        )
        self.out_btn.grid(row=0, column=0, padx=(0, 10))

        self.out_label = ctk.CTkLabel(
            row1, text="(same folder as PDF)",
            anchor="w", font=ctk.CTkFont(size=12),
        )
        self.out_label.grid(row=0, column=1, sticky="ew")

        # ── Row 2: Selected file label ───────────────────────────────────────
        self.file_label = ctk.CTkLabel(
            self, text="No file selected.",
            anchor="w", font=ctk.CTkFont(size=12),
        )
        self.file_label.grid(row=2, column=0, padx=22, sticky="ew")

        # ── Row 3: Log box ───────────────────────────────────────────────────
        self.log_box = ctk.CTkTextbox(
            self, state="disabled",
            font=ctk.CTkFont(family="Courier", size=12),
        )
        self.log_box.grid(row=3, column=0, padx=20, pady=6, sticky="nsew")

        # ── Row 4: Progress bar ──────────────────────────────────────────────
        self.progress = ctk.CTkProgressBar(self, mode="indeterminate")
        self.progress.grid(row=4, column=0, padx=20, pady=(0, 6), sticky="ew")
        self.progress.set(0)

        # ── Row 5: Action buttons ────────────────────────────────────────────
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=5, column=0, padx=20, pady=(0, 16), sticky="ew")
        btn_row.grid_columnconfigure((0, 1), weight=1)

        self.run_btn = ctk.CTkButton(
            btn_row, text="Run OCR", state="disabled",
            command=self._start_ocr, width=180,
            fg_color="#2d7d46", hover_color="#235f35",
        )
        self.run_btn.grid(row=0, column=0, padx=(0, 8))

        self.open_btn = ctk.CTkButton(
            btn_row, text="Open Output Folder",
            command=self._open_output, width=180,
            state="disabled",
        )
        self.open_btn.grid(row=0, column=1, padx=(8, 0))

    # ── Startup checks ───────────────────────────────────────────────────────

    def _check_tesseract_on_startup(self):
        found, msg = check_tesseract()
        if found:
            self._log(f"✓ Tesseract found: {msg}")
        else:
            self._log("⚠ WARNING: Tesseract not found!")
            self._log(msg)
            self._log("OCR on image-only PDFs will fail until Tesseract is installed.")

    # ── File selection ───────────────────────────────────────────────────────

    def _browse_pdf(self):
        path = filedialog.askopenfilename(
            title="Select PDF", filetypes=[("PDF files", "*.pdf")]
        )
        if path:
            self._set_input(path)

    def _on_drop(self, event):
        # tkinterdnd2 wraps paths with spaces in {braces}
        path = event.data.strip().strip("{}")
        if path.lower().endswith(".pdf"):
            self._set_input(path)
        else:
            messagebox.showerror("Wrong file type", "Please drop a PDF file.")

    def _set_input(self, path: str):
        self.input_path = path
        self.file_label.configure(text=f"Selected: {os.path.basename(path)}")
        if not self.output_dir:
            self.out_label.configure(text=os.path.dirname(path) or ".")
        self.run_btn.configure(state="normal")
        self.open_btn.configure(state="disabled")
        self._log_clear()
        self._log(f"PDF selected: {path}")

    def _pick_output(self):
        d = filedialog.askdirectory(title="Select Output Folder")
        if d:
            self.output_dir = d
            self.out_label.configure(text=d)

    # ── OCR pipeline ─────────────────────────────────────────────────────────

    def _start_ocr(self):
        if not self.input_path:
            return
        out = self.output_dir or os.path.dirname(self.input_path) or "."
        self.output_dir = out

        self.run_btn.configure(state="disabled")
        self.open_btn.configure(state="disabled")
        self.progress.configure(mode="indeterminate")
        self.progress.start()

        threading.Thread(
            target=self._ocr_worker,
            args=(self.input_path, out),
            daemon=True,
        ).start()

    def _ocr_worker(self, input_path: str, out_dir: str):
        stem = os.path.splitext(os.path.basename(input_path))[0]
        ocr_pdf = os.path.join(out_dir, f"{stem}_ocr.pdf")
        txt_out = os.path.join(out_dir, f"{stem}_text.txt")

        self._log("─" * 60)
        self._log(f"Input : {input_path}")
        self._log(f"Output: {out_dir}")
        self._log("─" * 60)

        # ── Step 1: Text layer check ────────────────────────────────────────
        self._log("[Step 1] Checking for existing text layer...")
        try:
            has_text = has_text_layer(input_path)
        except Exception as e:
            self._error(f"Failed to open PDF: {e}")
            return

        if has_text:
            self._log("  ✓ Text layer detected — skipping OCR, extracting text directly.")
            try:
                shutil.copy2(input_path, ocr_pdf)
                self._log(f"  Copied original PDF → {os.path.basename(ocr_pdf)}")
            except Exception as e:
                self._error(f"Failed to copy PDF: {e}")
                return
            self._extract_and_finish(ocr_pdf, txt_out, out_dir)

        else:
            self._log("  No text layer found — running OCRmyPDF...")
            # ── Step 2: OCRmyPDF ───────────────────────────────────────────
            self._log("[Step 2] Running OCRmyPDF...")
            run_ocr(
                input_path=input_path,
                output_path=ocr_pdf,
                log_callback=self._log,
                done_callback=lambda: self._extract_and_finish(ocr_pdf, txt_out, out_dir),
                error_callback=self._error,
            )

    def _extract_and_finish(self, ocr_pdf: str, txt_out: str, out_dir: str):
        """Step 3: extract text from OCR'd PDF, then signal completion."""
        self._log("[Step 3] Extracting text from PDF...")
        try:
            def page_cb(current, total):
                self._log(f"  Extracted page {current} / {total}")

            page_count = extract_text(ocr_pdf, txt_out, page_callback=page_cb)
            self._log(f"  ✓ {page_count} pages written to {os.path.basename(txt_out)}")
        except Exception as e:
            self._error(f"Text extraction failed: {e}")
            return

        self._log("─" * 60)
        self._log(f"✓ Complete. Files saved to: {out_dir}")
        self._done()

    # ── Thread-safe UI helpers ───────────────────────────────────────────────

    def _log(self, text: str):
        """Append a line to the log box (thread-safe via after())."""
        self.after(0, self._log_main, text)

    def _log_main(self, text: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.configure(state="disabled")
        self.log_box.see("end")

    def _log_clear(self):
        self.after(0, self._log_clear_main)

    def _log_clear_main(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    def _error(self, msg: str):
        self._log(f"✗ ERROR: {msg}")
        self.after(0, self._stop_progress)
        self.after(0, lambda: self.run_btn.configure(state="normal"))

    def _done(self):
        self.after(0, self._stop_progress)
        self.after(0, lambda: self.run_btn.configure(state="normal"))
        self.after(0, lambda: self.open_btn.configure(state="normal"))

    def _stop_progress(self):
        self.progress.stop()
        self.progress.configure(mode="determinate")
        self.progress.set(1)

    # ── Open output folder ───────────────────────────────────────────────────

    def _open_output(self):
        folder = self.output_dir or "."
        if sys.platform == "win32":
            os.startfile(folder)
        elif sys.platform == "darwin":
            import subprocess
            subprocess.Popen(["open", folder])
        else:
            import subprocess
            subprocess.Popen(["xdg-open", folder])


# ── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = App()
    app.mainloop()
