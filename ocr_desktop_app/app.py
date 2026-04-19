import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Local OCR PDF App")

static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

@app.get("/", response_class=HTMLResponse)
def index():
    html_path = static_dir / "index.html"
    return HTMLResponse(html_path.read_text(encoding="utf-8"))

@app.post("/ocr")
async def ocr_pdf(file: UploadFile = File(...)):
    # Basic validation
    if not file.filename.lower().endswith(".pdf"):
        return JSONResponse({"error": "Please upload a PDF file."}, status_code=400)

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        in_pdf = tmp_path / "input.pdf"
        out_pdf = tmp_path / "output_ocr.pdf"

        # Save upload
        with in_pdf.open("wb") as f_out:
            shutil.copyfileobj(file.file, f_out)

        # Run OCRmyPDF
        # --skip-text avoids re-OCR if text already exists
        # --optimize 1 keeps it reasonably sized
        cmd = [
            "ocrmypdf",
            "--skip-text",
            "--optimize",
            "1",
            str(in_pdf),
            str(out_pdf),
        ]

        try:
            proc = subprocess.run(cmd, capture_output=True, text=True)
        except FileNotFoundError:
            return JSONResponse(
                {"error": "ocrmypdf command not found. Is OCRmyPDF installed in this environment?"},
                status_code=500,
            )

        if proc.returncode != 0 or (not out_pdf.exists()):
            return JSONResponse(
                {
                    "error": "OCR failed.",
                    "stdout": proc.stdout[-4000:],
                    "stderr": proc.stderr[-4000:],
                },
                status_code=500,
            )

        # Return file
        return FileResponse(
            path=str(out_pdf),
            media_type="application/pdf",
            filename=(Path(file.filename).stem + "_OCR.pdf"),
        )
