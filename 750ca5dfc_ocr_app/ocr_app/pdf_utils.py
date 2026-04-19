"""
pdf_utils.py — PyMuPDF helpers for OCR app.

Functions:
    has_text_layer(pdf_path, threshold) -> bool
    extract_text(pdf_path, output_txt_path, page_callback) -> int
"""

import fitz  # PyMuPDF


def has_text_layer(pdf_path: str, threshold: int = 100) -> bool:
    """Return True if the PDF already has an extractable text layer.

    Sums characters across all pages. If total > threshold, we consider
    the document already searchable.
    """
    total_chars = 0
    with fitz.open(pdf_path) as doc:
        for page in doc:
            total_chars += len(page.get_text())
            if total_chars > threshold:
                return True
    return False


def extract_text(
    pdf_path: str,
    output_txt_path: str,
    page_callback=None,
) -> int:
    """Extract plain text from every page of pdf_path and write to output_txt_path.

    Args:
        pdf_path:        Path to the (OCR'd) PDF.
        output_txt_path: Destination .txt file path.
        page_callback:   Optional callable(current_page: int, total_pages: int).

    Returns:
        Number of pages processed.
    """
    with fitz.open(pdf_path) as doc:
        total = len(doc)
        with open(output_txt_path, "w", encoding="utf-8") as f:
            for i, page in enumerate(doc, start=1):
                text = page.get_text()
                f.write(f"--- Page {i} ---\n")
                f.write(text)
                f.write("\n")
                if page_callback:
                    page_callback(i, total)
    return total
