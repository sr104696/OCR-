import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
import threading
from pdf2image import convert_from_path
import pytesseract
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
import io

# Set Tesseract path if needed (Windows example)
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

class OCRApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF OCR Converter")
        self.root.geometry("500x200")
        
        self.label = tk.Label(root, text="Select a PDF file to OCR:")
        self.label.pack(pady=10)
        
        self.select_btn = tk.Button(root, text="Browse", command=self.select_pdf)
        self.select_btn.pack(pady=5)
        
        self.file_label = tk.Label(root, text="No file selected", fg="gray")
        self.file_label.pack(pady=5)
        
        self.progress = ttk.Progressbar(root, orient="horizontal", length=400, mode="determinate")
        self.progress.pack(pady=10)
        
        self.status = tk.Label(root, text="Ready")
        self.status.pack(pady=5)
        
        self.convert_btn = tk.Button(root, text="Start OCR", command=self.start_ocr, state="disabled")
        self.convert_btn.pack(pady=10)
        
        self.pdf_path = None

    def select_pdf(self):
        file_path = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf")])
        if file_path:
            self.pdf_path = file_path
            self.file_label.config(text=os.path.basename(file_path))
            self.convert_btn.config(state="normal")
            self.status.config(text="Ready to OCR")

    def start_ocr(self):
        if not self.pdf_path:
            return
        self.convert_btn.config(state="disabled")
        self.select_btn.config(state="disabled")
        # Run OCR in a separate thread to avoid GUI freeze
        threading.Thread(target=self.perform_ocr, daemon=True).start()

    def perform_ocr(self):
        try:
            self.update_status("Extracting pages...")
            # Convert PDF to images (adjust DPI for quality vs speed)
            images = convert_from_path(self.pdf_path, dpi=200)
            total_pages = len(images)
            self.progress["maximum"] = total_pages
            
            ocr_results = []
            for i, image in enumerate(images):
                self.update_status(f"OCR processing page {i+1}/{total_pages}")
                # Perform OCR
                text = pytesseract.image_to_string(image, lang='eng')
                ocr_results.append((image, text))
                self.update_progress(i+1)
            
            self.update_status("Generating searchable PDF...")
            output_path = self.pdf_path.replace(".pdf", "_OCR.pdf")
            self.create_searchable_pdf(ocr_results, output_path)
            
            self.root.after(0, self.ocr_complete, output_path)
        except Exception as e:
            self.root.after(0, self.ocr_error, str(e))

    def create_searchable_pdf(self, ocr_data, output_path):
        """Create a PDF with the original image and an invisible text layer."""
        # We'll create a PDF with each page as an image plus hidden text
        # Using reportlab to overlay text on images
        c = canvas.Canvas(output_path, pagesize=letter)
        width, height = letter
        
        for img, text in ocr_data:
            # Convert PIL image to bytes for reportlab
            img_buffer = io.BytesIO()
            img.save(img_buffer, format='PNG')
            img_buffer.seek(0)
            
            # Draw image to fit page
            c.drawImage(ImageReader(img_buffer), 0, 0, width=width, height=height, preserveAspectRatio=True)
            
            # Add invisible text layer (set text rendering mode to 3 = invisible)
            c.setFillColorRGB(0,0,0, alpha=0)  # transparent fill
            c.setStrokeColorRGB(0,0,0, alpha=0) # transparent stroke
            text_obj = c.beginText()
            text_obj.setTextRenderMode(3)  # Invisible
            text_obj.setFont("Helvetica", 10)
            # Place text at the top (you can parse OCR bounding boxes for precise placement)
            text_obj.setTextOrigin(10, height-20)
            text_obj.textLines(text)
            c.drawText(text_obj)
            
            c.showPage()
        c.save()

    def update_status(self, msg):
        self.root.after(0, lambda: self.status.config(text=msg))

    def update_progress(self, value):
        self.root.after(0, lambda: self.progress.config(value=value))

    def ocr_complete(self, output_path):
        self.status.config(text="OCR Complete!")
        self.select_btn.config(state="normal")
        self.convert_btn.config(state="normal")
        self.progress["value"] = 0
        messagebox.showinfo("Success", f"OCR PDF saved as:\n{output_path}")

    def ocr_error(self, error_msg):
        self.status.config(text="Error occurred")
        self.select_btn.config(state="normal")
        self.convert_btn.config(state="normal")
        messagebox.showerror("Error", f"An error occurred:\n{error_msg}")

if __name__ == "__main__":
    root = tk.Tk()
    app = OCRApp(root)
    root.mainloop()