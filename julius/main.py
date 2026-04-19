import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
import threading

from app.ocr_engine import (
    check_tesseract_installed,
    pdf_has_text_layer,
    run_ocrmypdf,
    extract_text_pymupdf,
)
from app.utils import open_folder_in_os


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode('dark')
        ctk.set_default_color_theme('dark-blue')

        self.title('PDF OCR Utility')
        self.geometry('800x520')
        self.minsize(760, 480)

        self.input_pdf_path = None
        self.output_dir_path = None
        self.status_var = tk.StringVar(value='Ready.')
        self.progress_var = tk.DoubleVar(value=0.0)

        self._build_ui()
        self._startup_checks()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        header = ctk.CTkLabel(self, text='PDF OCR Utility', font=ctk.CTkFont(size=22, weight='bold'))
        header.grid(row=0, column=0, padx=20, pady=(18, 6), sticky='w')

        sub = ctk.CTkLabel(self, text='Make PDFs searchable with OCRmyPDF and extract text to a .txt file.')
        sub.grid(row=1, column=0, padx=20, pady=(0, 14), sticky='w')

        top = ctk.CTkFrame(self)
        top.grid(row=2, column=0, padx=20, pady=0, sticky='ew')
        top.grid_columnconfigure(1, weight=1)

        self.btn_pick_pdf = ctk.CTkButton(top, text='Choose PDF...', command=self.pick_pdf)
        self.btn_pick_pdf.grid(row=0, column=0, padx=(14, 10), pady=14, sticky='w')

        self.pdf_label_var = tk.StringVar(value='No PDF selected')
        pdf_label = ctk.CTkLabel(top, textvariable=self.pdf_label_var, anchor='w')
        pdf_label.grid(row=0, column=1, padx=(0, 14), pady=14, sticky='ew')

        self.btn_pick_out = ctk.CTkButton(top, text='Output folder...', command=self.pick_output_folder)
        self.btn_pick_out.grid(row=1, column=0, padx=(14, 10), pady=(0, 14), sticky='w')

        self.out_label_var = tk.StringVar(value='No output folder selected')
        out_label = ctk.CTkLabel(top, textvariable=self.out_label_var, anchor='w')
        out_label.grid(row=1, column=1, padx=(0, 14), pady=(0, 14), sticky='ew')

        mid = ctk.CTkFrame(self)
        mid.grid(row=3, column=0, padx=20, pady=(14, 0), sticky='nsew')
        mid.grid_columnconfigure(0, weight=1)

        self.log_text = ctk.CTkTextbox(mid, wrap='word')
        self.log_text.grid(row=0, column=0, padx=14, pady=14, sticky='nsew')
        self.log_text.configure(state='disabled')

        bottom = ctk.CTkFrame(self)
        bottom.grid(row=4, column=0, padx=20, pady=14, sticky='ew')
        bottom.grid_columnconfigure(1, weight=1)

        self.btn_run = ctk.CTkButton(bottom, text='Run OCR + Extract Text', command=self.on_run)
        self.btn_run.grid(row=0, column=0, padx=(14, 10), pady=14, sticky='w')

        self.progress = ctk.CTkProgressBar(bottom)
        self.progress.grid(row=0, column=1, padx=(0, 14), pady=14, sticky='ew')
        self.progress.set(0)

        status = ctk.CTkLabel(self, textvariable=self.status_var)
        status.grid(row=5, column=0, padx=20, pady=(0, 14), sticky='w')

    def _startup_checks(self):
        ok, msg = check_tesseract_installed()
        if not ok:
            messagebox.showerror('Missing dependency: Tesseract', msg)
            self._log(msg)
            self.status_var.set('Tesseract missing. Install Tesseract, then restart.')
            self.btn_run.configure(state='disabled')
        else:
            self._log('Tesseract OK: ' + msg)

    def _log(self, s):
        self.log_text.configure(state='normal')
        self.log_text.insert('end', s + '\n')
        self.log_text.see('end')
        self.log_text.configure(state='disabled')

    def pick_pdf(self):
        path = filedialog.askopenfilename(title='Choose a PDF', filetypes=[('PDF files', '*.pdf')])
        if not path:
            return
        self.input_pdf_path = Path(path)
        self.pdf_label_var.set(str(self.input_pdf_path))
        self._log('Selected PDF: ' + str(self.input_pdf_path))

    def pick_output_folder(self):
        path = filedialog.askdirectory(title='Choose an output folder')
        if not path:
            return
        self.output_dir_path = Path(path)
        self.out_label_var.set(str(self.output_dir_path))
        self._log('Output folder: ' + str(self.output_dir_path))

    def _set_busy(self, busy):
        state = 'disabled' if busy else 'normal'
        self.btn_pick_pdf.configure(state=state)
        self.btn_pick_out.configure(state=state)
        self.btn_run.configure(state=state)

    def on_run(self):
        if self.input_pdf_path is None or not self.input_pdf_path.exists():
            messagebox.showwarning('Missing input', 'Please choose a PDF file.')
            return
        if self.output_dir_path is None or not self.output_dir_path.exists():
            messagebox.showwarning('Missing output folder', 'Please choose an output folder.')
            return

        self._set_busy(True)
        self.progress.set(0)
        self.status_var.set('Working...')

        t = threading.Thread(target=self._run_pipeline, daemon=True)
        t.start()

    def _run_pipeline(self):
        try:
            in_pdf = self.input_pdf_path
            out_dir = self.output_dir_path
            stem = in_pdf.stem

            self._log('Inspecting PDF for text layer...')
            has_text = pdf_has_text_layer(in_pdf)
            self._log('Text layer detected: ' + str(has_text))

            searchable_pdf = out_dir / (stem + '_searchable.pdf')
            txt_path = out_dir / (stem + '.txt')

            if has_text:
                self._log('Skipping OCR (PDF already has text layer).')
                shutil.copyfile(in_pdf, searchable_pdf)
            else:
                self._log('Running OCRmyPDF...')
                run_ocrmypdf(in_pdf, searchable_pdf, log_cb=self._log)

            self.progress.set(0.7)
            self._log('Extracting text with PyMuPDF...')
            text = extract_text_pymupdf(searchable_pdf)
            txt_path.write_text(text, encoding='utf-8', errors='replace')
            self._log('Wrote text file: ' + str(txt_path))

            self.progress.set(1.0)
            self.status_var.set('Done. Outputs saved.')
            self._log('Wrote searchable PDF: ' + str(searchable_pdf))
            self._log('Done.')

            # Open folder for convenience
            try:
                open_folder_in_os(out_dir)
            except Exception:
                pass

        except Exception as e:
            self.status_var.set('Error occurred.')
            self._log('ERROR: ' + str(e))
            messagebox.showerror('Error', str(e))
        finally:
            self._set_busy(False)


if __name__ == '__main__':
    app = App()
    app.mainloop()
