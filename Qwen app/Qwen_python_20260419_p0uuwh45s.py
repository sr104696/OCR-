import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from PIL import Image, ImageGrab
import pytesseract
from pdf2image import convert_from_path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
import tempfile
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OCRApp:
    """Desktop OCR Application - Converts PDFs to searchable OCR PDFs and/or text."""

    def __init__(self, root):
        self.root = root
        self.root.title("PDF OCR Tool")
        self.root.geometry("750x650")
        self.root.minsize(600, 500)

        # Default Tesseract path detection
        self.tesseract_cmd = self._detect_tesseract()

        # State
        self.input_files = []
        self.output_dir = tk.StringVar(value=os.path.expanduser("~/Documents"))
        self.processing = False
        self.cancellationToken = False
        self.current_file_index = 0
        self.total_files = 0

        self._build_ui()
        self._load_settings()

    def _detect_tesseract(self):
        """Try to detect Tesseract installation."""
        candidates = [
            "tesseract",
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            "/usr/bin/tesseract",
            "/opt/homebrew/bin/tesseract",
        ]
        for cmd in candidates:
            try:
                result = os.popen(f'"{cmd}" --version 2>&1').read()
                if "tesseract" in result.lower():
                    return cmd
            except Exception:
                continue
        return None

    def _build_ui(self):
        """Build the entire UI."""
        main_frame = ttk.Frame(self.root, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- Header ---
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 10))

        title_label = ttk.Label(
            header_frame,
            text="📄 PDF OCR Tool",
            font=("Segoe UI", 16, "bold"),
        )
        title_label.pack(side=tk.LEFT)

        status_label = ttk.Label(
            header_frame, text="Ready", foreground="gray", font=("Segoe UI", 9)
        )
        status_label.pack(side=tk.RIGHT)
        self.status_var = tk.StringVar(value="Ready — Configure Tesseract path below if needed.")
        self.status_label = status_label

        # --- Tesseract Path ---
        tess_frame = ttk.LabelFrame(main_frame, text="🔧 Tesseract Configuration", padding=10)
        tess_frame.pack(fill=tk.X, pady=(0, 10))

        tess_row = ttk.Frame(tess_frame)
        tess_row.pack(fill=tk.X)

        ttk.Label(tess_row, text="Executable:").pack(side=tk.LEFT, padx=(0, 5))
        self.tess_path_var = tk.StringVar(value=self.tesseract_cmd or "")
        self.tess_entry = ttk.Entry(tess_row, textvariable=self.tess_path_var, width=40)
        self.tess_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        browse_btn = ttk.Button(
            tess_row, text="Browse...", command=self._browse_tesseract
        )
        browse_btn.pack(side=tk.LEFT)

        test_btn = ttk.Button(
            tess_row, text="Test", command=self._test_tesseract
        )
        test_btn.pack(side=tk.LEFT, padx=(5, 0))

        self.tess_status_lbl = ttk.Label(tess_row, text="", foreground="green")
        self.tess_status_lbl.pack(side=tk.LEFT, padx=(10, 0))

        # --- Input Section ---
        input_frame = ttk.LabelFrame(main_frame, text="📥 Input PDF(s)", padding=10)
        input_frame.pack(fill=tk.X, pady=(0, 10))

        input_row = ttk.Frame(input_frame)
        input_row.pack(fill=tk.X)

        self.file_listbox = tk.Listbox(
            input_row, height=4, selectmode=tk.EXTENDED,
            font=("Consolas", 10), bg="#f8f8f8", relief=tk.SUNKEN
        )
        self.file_listbox.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.file_scrollbar = ttk.Scrollbar(input_row, orient=tk.VERTICAL, command=self.file_listbox.yview)
        self.file_listbox.config(yscrollcommand=self.file_scrollbar.set)
        self.file_scrollbar.pack(side=tk.LEFT, fill=tk.Y)

        btn_col = ttk.Frame(input_row)
        btn_col.pack(side=tk.LEFT, padx=(5, 0))

        add_pdf_btn = ttk.Button(btn_col, text="Add PDF", command=self._add_files)
        add_pdf_btn.pack(pady=2)
        add_folder_btn = ttk.Button(btn_col, text="Add Folder", command=self._add_folder)
        add_folder_btn.pack(pady=2)
        remove_btn = ttk.Button(btn_col, text="Remove", command=self._remove_selected)
        remove_btn.pack(pady=2)
        clear_btn = ttk.Button(btn_col, text="Clear All", command=self._clear_files)
        clear_btn.pack(pady=2)

        # --- Options ---
        options_frame = ttk.LabelFrame(main_frame, text="⚙️ Processing Options", padding=10)
        options_frame.pack(fill=tk.X, pady=(0, 10))

        opt_grid = ttk.Frame(options_frame)
        opt_grid.pack(fill=tk.X)

        # Column 1
        col1 = ttk.Frame(opt_grid)
        col1.grid(row=0, column=0, sticky=tk.W, padx=(0, 20))

        ttk.Label(col1, text="OCR Languages:").pack(anchor=tk.W)
        self.lang_var = tk.StringVar(value="eng")
        lang_combo = ttk.Combobox(col1, textvariable=self.lang_var, width=25)
        lang_combo["values"] = ["eng", "eng+deu", "eng+fra", "eng+spa", "eng+por", "eng+ita", "eng+jpn", "eng+chi_sim", "auto"]
        lang_combo.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(col1, text="Page DPI:").pack(anchor=tk.W)
        self.dpi_var = tk.StringVar(value="300")
        dpi_spin = ttk.Spinbox(col1, from_=100, to=600, increment=50, textvariable=self.dpi_var, width=8)
        dpi_spin.pack(anchor=tk.W, pady=(0, 8))

        # Column 2
        col2 = ttk.Frame(opt_grid)
        col2.grid(row=0, column=1, sticky=tk.W)

        self.output_text_var = tk.BooleanVar(value=True)
        chk1 = ttk.Checkbutton(col2, text="Output plain text (.txt)", variable=self.output_text_var)
        chk1.pack(anchor=tk.W, pady=(0, 4))

        self.output_searchable_var = tk.BooleanVar(value=True)
        chk2 = ttk.Checkbutton(col2, text="Output searchable PDF", variable=self.output_searchable_var)
        chk2.pack(anchor=tk.W, pady=(0, 4))

        self.overlay_var = tk.BooleanVar(value=False)
        chk3 = ttk.Checkbutton(col2, text="Include page images in output PDF (creates larger file)", variable=self.overlay_var)
        chk3.pack(anchor=tk.W, pady=(0, 4))

        self.strip_var = tk.BooleanVar(value=False)
        chk4 = ttk.Checkbutton(col2, text="Strip original images (text-only PDF)", variable=self.strip_var)
        chk4.pack(anchor=tk.W, pady=(0, 4))

        # --- Output Directory ---
        out_frame = ttk.Frame(options_frame)
        out_frame.pack(fill=tk.X, pady=(5, 0))
        ttk.Label(out_frame, text="Output folder:").pack(side=tk.LEFT, padx=(0, 5))
        self.output_dir_entry = ttk.Entry(out_frame, textvariable=self.output_dir, width=45)
        self.output_dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        ttk.Button(out_frame, text="Browse...", command=self._browse_output).pack(side=tk.LEFT)

        # --- Progress ---
        progress_frame = ttk.LabelFrame(main_frame, text="📊 Progress", padding=10)
        progress_frame.pack(fill=tk.X, pady=(0, 10))

        self.progress_bar = ttk.Progressbar(progress_frame, mode="determinate")
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))

        progress_info_frame = ttk.Frame(progress_frame)
        progress_info_frame.pack(fill=tk.X)

        self.progress_text = ttk.Label(progress_info_frame, text="No files queued.", anchor=tk.W)
        self.progress_text.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.file_progress_text = ttk.Label(progress_info_frame, text="", anchor=tk.E)
        self.file_progress_text.pack(side=tk.RIGHT)

        # --- Buttons ---
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(5, 0))

        self.start_btn = ttk.Button(btn_frame, text="🚀 Start OCR", command=self._start_processing)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 5))

        self.cancel_btn = ttk.Button(btn_frame, text="⏹ Cancel", command=self._cancel_processing, state=tk.DISABLED)
        self.cancel_btn.pack(side=tk.LEFT, padx=(0, 5))

        self.open_output_btn = ttk.Button(
            btn_frame, text="📂 Open Output Folder", command=self._open_output_dir,
            state=tk.DISABLED
        )
        self.open_output_btn.pack(side=tk.LEFT, padx=(0, 5))

        # Separator
        ttk.Separator(main_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(5, 0))

        # Log area
        log_frame = ttk.LabelFrame(main_frame, text="📋 Activity Log", padding=5)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 0))

        self.log_text = tk.Text(log_frame, height=6, wrap=tk.WORD, font=("Consolas", 9), bg="#1e1e1e", fg="#d4d4d4")
        self.log_scroll = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.config(yscrollcommand=self.log_scroll.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.log_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self._log("Application started. Add PDF files and configure settings.")

    # ---- File Management ----

    def _add_files(self):
        files = filedialog.askopenfilenames(
            title="Select PDF Files",
            filetypes=[("PDF Files", "*.pdf"), ("All Files", "*.*")],
        )
        for f in files:
            if f not in self.input_files:
                self.input_files.append(f)
                self.file_listbox.insert(tk.END, f)
        self._update_status(f"{len(self.input_files)} file(s) loaded")
        self._save_settings()

    def _add_folder(self):
        folder = filedialog.askdirectory(title="Select Folder Containing PDFs")
        if folder:
            count = 0
            for root, dirs, filenames in os.walk(folder):
                for fn in sorted(filenames):
                    if fn.lower().endswith(".pdf"):
                        fp = os.path.join(root, fn)
                        if fp not in self.input_files:
                            self.input_files.append(fp)
                            self.file_listbox.insert(tk.END, fp)
                            count += 1
            self._update_status(f"Added {count} PDF(s) from folder")
            self._save_settings()

    def _remove_selected(self):
        selected = list(self.file_listbox.curselection())
        for idx in reversed(selected):
            del self.input_files[idx]
            self.file_listbox.delete(idx)
        self._update_status(f"{len(self.input_files)} file(s) remaining")
        self._save_settings()

    def _clear_files(self):
        self.input_files.clear()
        self.file_listbox.delete(0, tk.END)
        self._update_status("Files cleared")

    # ---- Tesseract ----

    def _browse_tesseract(self):
        if sys.platform == "win32":
            path = filedialog.askopenfilename(
                title="Select tesseract.exe",
                filetypes=[("Executable", "*.exe"), ("All Files", "*.*")],
            )
        else:
            path = filedialog.askopenfilename(
                title="Select tesseract binary",
                filetypes=[("Executable", "*"), ("All Files", "*.*")],
            )
        if path:
            self.tess_path_var.set(path)
            self._test_tesseract()

    def _test_tesseract(self):
        tess_cmd = self.tess_path_var.get().strip()
        if not tess_cmd:
            self.tess_status_lbl.config(text="(no path set)", foreground="red")
            return
        try:
            old_cmd = pytesseract.pytesseract.tesseract_cmd
            pytesseract.pytesseract.tesseract_cmd = tess_cmd
            version = os.popen(f'"{tess_cmd}" --version 2>&1').read()
            ver_line = version.split("\n")[0] if version else "OK"
            self.tess_status_lbl.config(text=f"✓ {ver_line}", foreground="green")
            self.tesseract_cmd = tess_cmd
            self._log(f"Tesseract verified: {ver_line}")
        except Exception as e:
            self.tess_status_lbl.config(text=f"✗ {e}", foreground="red")
            self.tesseract_cmd = None
            self._log(f"Tesseract error: {e}")

    # ---- Output ----

    def _browse_output(self):
        folder = filedialog.askdirectory(title="Select Output Folder")
        if folder:
            self.output_dir.set(folder)
            self._save_settings()

    def _open_output_dir(self):
        d = self.output_dir.get()
        if os.path.isdir(d):
            if sys.platform == "win32":
                os.startfile(d)
            elif sys.platform == "darwin":
                os.system(f"open '{d}'")
            else:
                os.system(f"xdg-open '{d}'")

    # ---- Settings Persistence ----

    def _save_settings(self):
        try:
            settings = {
                "tesseract_cmd": self.tess_path_var.get(),
                "output_dir": self.output_dir.get(),
                "lang": self.lang_var.get(),
                "dpi": self.dpi_var.get(),
                "output_text": self.output_text_var.get(),
                "output_searchable": self.output_searchable_var.get(),
            }
            with open(os.path.expanduser("~/.ocr_app_settings.json"), "w") as f:
                json.dump(settings, f)
        except Exception:
            pass

    def _load_settings(self):
        try:
            path = os.path.expanduser("~/.ocr_app_settings.json")
            if os.path.exists(path):
                with open(path) as f:
                    s = json.load(f)
                self.tess_path_var.set(s.get("tesseract_cmd", ""))
                self.output_dir.set(s.get("output_dir", self.output_dir.get()))
                self.lang_var.set(s.get("lang", "eng"))
                self.dpi_var.set(s.get("dpi", "300"))
                self.output_text_var.set(s.get("output_text", True))
                self.output_searchable_var.set(s.get("output_searchable", True))
        except Exception:
            pass

    # ---- Logging & Status ----

    def _log(self, msg):
        timestamp = self._timestamp()
        self.log_text.insert(tk.END, f"[{timestamp}] {msg}\n", "normal")
        self.log_text.see(tk.END)
        self.root.update_idletasks()

    def _timestamp(self):
        from datetime import datetime
        return datetime.now().strftime("%H:%M:%S")

    def _update_status(self, msg):
        self.status_var.set(msg)
        self.status_label.config(text=msg)

    # ---- Processing ----

    def _start_processing(self):
        if not self.input_files:
            messagebox.showwarning("No Files", "Please add at least one PDF file.")
            return

        if not self.tess_path_var.get().strip():
            messagebox.showerror("Missing Tesseract", "Please set and verify the Tesseract executable path.")
            return

        if not os.path.isdir(self.output_dir.get()):
            messagebox.showerror("Invalid Output Dir", "Output folder does not exist.")
            return

        self.processing = True
        self.cancellationToken = False
        self.current_file_index = 0
        self.total_files = len(self.input_files)

        self.start_btn.config(state=tk.DISABLED)
        self.cancel_btn.config(state=tk.NORMAL)
        self.open_output_btn.config(state=tk.DISABLED)
        self.progress_bar.config(value=0)

        thread = threading.Thread(target=self._process_all, daemon=True)
        thread.start()

    def _cancel_processing(self):
        self.cancellationToken = True
        self._log("Cancellation requested... waiting for safe stop.")

    def _process_all(self):
        total = len(self.input_files)
        success_count = 0
        fail_count = 0

        try:
            for i, filepath in enumerate(self.input_files):
                if self.cancellationToken:
                    self._log("Cancelled by user.")
                    break

                self.current_file_index = i + 1
                fname = os.path.basename(filepath)
                self._log(f"── Processing ({i+1}/{total}): {fname} ──")
                self.file_progress_text.config(text=f"{i+1}/{total}: {fname}")

                try:
                    self._process_single_pdf(filepath, i + 1, total)
                    success_count += 1
                except Exception as e:
                    fail_count += 1
                    self._log(f"ERROR processing {fname}: {e}")
                    logger.exception(e)

                if self.cancellationToken:
                    break

                self.progress_bar.config(value=((i + 1) / total) * 100)
                self.root.update_idletasks()

        finally:
            self.processing = False
            self.start_btn.config(state=tk.NORMAL)
            self.cancel_btn.config(state=tk.DISABLED)
            self.open_output_btn.config(state=tk.NORMAL)

            summary = f"\n{'='*40}\nDone! {success_count} succeeded, {fail_count} failed."
            if fail_count > 0:
                summary += " Check log for errors."
            self._log(summary)
            self.file_progress_text.config(text="Complete!")
            self._update_status(f"Finished: {success_count} ok, {fail_count} failed")

    def _process_single_pdf(self, filepath, current, total):
        fname = os.path.basename(filepath)
        base = os.path.splitext(fname)[0]
        page_count = self._get_page_count(filepath)
        self._log(f"  Pages: {page_count}")

        # Convert PDF to images
        dpi = int(self.dpi_var.get())
        self._log(f"  Converting to images @ {dpi} DPI...")
        pages = convert_from_path(filepath, dpi=dpi)
        self._log(f"  Converted {len(pages)} page(s).")

        langs = self.lang_var.get()
        ocr_config = "--oem 3 --psm 6"  # OEM 3 = default, PSM 6 = uniform block

        # Collect results per page
        page_texts = []

        for p_idx, img in enumerate(pages):
            if self.cancellationToken:
                raise KeyboardInterrupt()

            pct = ((p_idx + 1) / len(pages)) * 100
            self._log(f"  OCR Page {p_idx+1}/{len(pages)} ({pct:.0f}%)...")
            self.progress_bar.config(value=((current - 1 + pct/100) / total) * 100)
            self.root.update_idletasks()

            text = pytesseract.image_to_string(img, lang=langs, config=ocr_config)
            page_texts.append(text.strip())

        # Build output files
        output_dir = self.output_dir.get()
        os.makedirs(output_dir, exist_ok=True)

        if self.output_text_var.get():
            txt_path = os.path.join(output_dir, f"{base}_OCR.txt")
            with open(txt_path, "w", encoding="utf-8") as f:
                for p_idx, text in enumerate(page_texts):
                    if p_idx > 0:
                        f.write("\n\n" + "=" * 60 + "\n\n")
                    f.write(text)
            self._log(f"  ✅ Text saved: {txt_path}")

        if self.output_searchable_var.get():
            pdf_path = self._build_searchable_pdf(
                filepath, pages, page_texts, output_dir, base
            )
            if pdf_path:
                self._log(f"  ✅ Searchable PDF saved: {pdf_path}")

    def _get_page_count(self, filepath):
        try:
            return len(convert_from_path(filepath, first_page=1, last_page=1, dpi=1))
        except Exception:
            return "?"

    def _build_searchable_pdf(self, filepath, pages, page_texts, output_dir, base):
        """Create a searchable PDF using reportlab with invisible text overlays."""
        pdf_path = os.path.join(output_dir, f"{base}_searchable.pdf")

        temp_images = []
        try:
            for img in pages:
                tf = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                img.save(tf.name, "PNG")
                temp_images.append(tf)

            packet_size = letter  # letter size
            c = canvas.Canvas(pdf_path, pagesize=packet_size)
            w, h = packet_size

            for p_idx in range(len(pages)):
                # Draw the page image
                if self.overlay_var.get():
                    img_reader = ImageReader(temp_images[p_idx].name)
                    # Scale image to fit page
                    img_w, img_h = pages[p_idx].size
                    scale = min(w / img_w, h / img_h)
                    draw_w = img_w * scale
                    draw_h = img_h * scale
                    offset_x = (w - draw_w) / 2
                    offset_y = (h - draw_h) / 2
                    c.drawImage(img_reader, offset_x, offset_y, draw_w, draw_h)

                # Add invisible text layer
                text = page_texts[p_idx]
                if text:
                    self._add_text_layer(c, text, w, h, p_idx, pages[p_idx])

                c.showPage()

            c.save()
            return pdf_path

        finally:
            for tf in temp_images:
                try:
                    os.unlink(tf.name)
                except Exception:
                    pass

    def _add_text_layer(self, canvas_obj, text, page_w, page_h, page_num, pil_image):
        """Overlay invisible text on the PDF page."""
        try:
            # Get bounding boxes for each word
            data = pytesseract.image_to_data(
                pil_image, lang="eng", output_type=pytesseract.Output.DICT
            )
        except Exception:
            # Fallback: just place text centered
            canvas_obj.setFont("Helvetica", 1)
            canvas_obj.setFillColorAlpha("#ffffff", 0)
            canvas_obj.drawString(0, 0, text[:200])
            return

        box_texts = []
        n_boxes = len(data["text"])
        for i in range(n_boxes):
            confidence = int(float(data["conf"][i]))
            if confidence < 20:
                continue
            x = data["left"][i]
            y = data["top"][i]
            w = data["width"][i]
            h = data["height"][i]
            txt = data["text"][i].strip()
            if txt:
                box_texts.append((x, y, w, h, txt))

        if not box_texts:
            return

        # Calculate scaling factors
        img_w, img_h = pil_image.size
        # Assuming the image is scaled to fit the page (letter = 612x792 points)
        scale_x = page_w / img_w
        scale_y = page_h / img_h

        canvas_obj.setFont("Helvetica", 1)
        canvas_obj.setFillColorAlpha("#ffffff", 0)

        for x, y, bw, bh, txt in box_texts:
            px = x * scale_x
            py = page_h - (y + bh) * scale_y  # flip Y
            canvas_obj.drawString(px, py, txt)

    # ---- Entry Point ----

    def run(self):
        """Start the event loop."""
        self.root.mainloop()


def main():
    root = tk.Tk()
    app = OCRApp(root)
    app.run()


if __name__ == "__main__":
    main()